
import fnmatch
import gzip
import io
import shutil
import struct
from pathlib import Path
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P2IS FR Tool  ·  Persona 2 Innocent Sin PSP (EUR ULES01557)
============================================================
Outil de traduction fan-made : extraction, décodage, traduction, rebuild ISO.

Pipeline complet :
  ISO → P2PT_ALL.cpk → event.bin → scripts (0-398) → JSON à traduire
  JSON traduits → scripts encodés → event.bin patché → ISO finale

Fichiers supplémentaires : CD_SHOP.BIN · F_BE.BNP · TM_EVE.BNP · MMAP01-06.BNP

Auteurs : chenetulipe & GarloulouLeAsriel
GitHub  : https://github.com/chenetulipe/P2-FR-IS-PSP
"""

import pycdlib
from p2is.utils import SCAN_TARGETS
from p2is.core.cpk import extract_cpk
from p2is.utils import save_offsets, load_offsets
from p2is.parsers.bin_parser import scan_bnp_bin
from p2is.parsers.lz_bnp_parser import FICHIERS_LZ, scan_lz_bnp
from p2is.parsers.climax_parser import scan_climax
def extract_cpk_from_iso(iso_path: str, out_dir: Path, log_fn, pspdecrypt_path: str = "") -> str:
    """Localise et extrait P2PT_ALL.cpk depuis l'ISO (ou le dossier extrait), ainsi que l'EBOOT.BIN."""
    iso_p = Path(iso_path)
    
    # --- Cas 1 : L'utilisateur a fourni un dossier (ISO decompressé) ---
    if iso_p.is_dir():
        if log_fn:
            log_fn(f"Lecture du dossier ISO : {iso_path}", "info")
            
        cpk_src = iso_p / "PSP_GAME" / "USRDIR" / "pack" / "P2PT_ALL.cpk"
        eboot_src = iso_p / "PSP_GAME" / "SYSDIR" / "EBOOT.BIN"
        
        out_dir.mkdir(parents=True, exist_ok=True)
        out_cpk = out_dir / "P2PT_ALL.cpk"
        out_eboot = out_dir / "EBOOT.BIN"
        
        if cpk_src.exists():
            shutil.copy2(cpk_src, out_cpk)
            if log_fn: log_fn("  P2PT_ALL.cpk copié depuis le dossier.", "ok")
        else:
            raise Exception("P2PT_ALL.cpk introuvable dans le dossier fourni.")
            
        if eboot_src.exists():
            shutil.copy2(eboot_src, out_eboot)
            if log_fn: log_fn("  EBOOT.BIN copié depuis le dossier.", "ok")
            
    # --- Cas 2 : L'utilisateur a fourni un fichier .iso ---
    else:
        if log_fn:
            log_fn("Lecture de l'ISO...", "info")
        if log_fn:
            log_fn(f"  Taille globale : {iso_p.stat().st_size//1024//1024} MB", "info")

        # 1. Extraction du CPK : position et taille lues dans la table de l'ISO.
        # (L'ancienne méthode chargeait toute l'ISO en mémoire et copiait tout ce
        # qui suit le premier « CPK » : faux sur une ISO dont le CPK a été déplacé.)
        pos = size = None
        try:
            cd = pycdlib.PyCdlib()
            cd.open(iso_path)
            for nom in ("/PSP_GAME/USRDIR/PACK/P2PT_ALL.CPK;1", "/PSP_GAME/USRDIR/pack/P2PT_ALL.cpk"):
                try:
                    rec = cd.get_record(iso_path=nom)
                    pos, size = rec.extent_location() * 2048, rec.get_data_length()
                    break
                except Exception:
                    continue
            cd.close()
        except Exception:
            pass
        if pos is None:
            iso = open(iso_path, "rb").read()
            pos = iso.find(b"CPK ")
            if pos == -1:
                raise Exception(
                    "Fichier CPK introuvable dans l'ISO.\nVérifie qu'il s'agit bien d'une ISO ULES01557."
                )
            size = len(iso) - pos
            del iso
        if log_fn:
            log_fn(f"  CPK trouvé à l'offset 0x{pos:08X}", "info")

        offs = load_offsets()
        offs["iso_path"] = iso_path
        offs["cpk_offset_in_iso"] = pos
        save_offsets(offs)

        out_dir.mkdir(parents=True, exist_ok=True)
        out_cpk = out_dir / "P2PT_ALL.cpk"
        with open(iso_path, "rb") as src, open(out_cpk, "wb") as f:
            src.seek(pos)
            reste = size
            while reste > 0:
                bloc = src.read(min(reste, 16 * 1024 * 1024))
                if not bloc:
                    break
                f.write(bloc)
                reste -= len(bloc)
        if log_fn:
            log_fn(f"  P2PT_ALL.cpk sauvegardé ({size//1024//1024} MB)", "ok")
            
        # 2. Extraction de l'EBOOT avec pycdlib
        try:
            cd = pycdlib.PyCdlib()
            cd.open(iso_path)
            out_eboot = out_dir / "EBOOT.BIN"
            try:
                cd.get_file_from_iso(str(out_eboot), iso_path='/PSP_GAME/SYSDIR/EBOOT.BIN;1')
            except Exception:
                cd.get_file_from_iso(str(out_eboot), iso_path='/PSP_GAME/SYSDIR/EBOOT.BIN')
            cd.close()
            if log_fn:
                log_fn("  EBOOT.BIN extrait avec succès de l'ISO.", "ok")
        except Exception as e:
            if log_fn:
                log_fn(f"  Erreur lors de l'extraction de l'EBOOT : {e}", "error")

    # --- Decryptage EBOOT (Commun aux deux cas) ---
    out_eboot = out_dir / "EBOOT.BIN"
    eboot_dec_out = out_dir / "EBOOT_DECRYPTED.BIN"
    if out_eboot.exists():
        with open(out_eboot, "rb") as f:
            magic = f.read(4)
        
        if magic == b"\x7fELF":
            if log_fn: log_fn("  L'EBOOT est deja au format ELF decrypte ! Copie directe.", "ok")
            # `import shutil` vivait ici : il rendait shutil local a toute la
            # fonction, et la ligne 49 l'utilise avant. Il est en tete de module.
            shutil.copy2(out_eboot, eboot_dec_out)
        else:
            # C'etait un sous-processus qui cherchait decrypt_eboot.py a trois
            # endroits possibles, avec un `creationflags=CREATE_NO_WINDOW` qui
            # n'existe que sous Windows. L'outil est dans le paquet : on
            # l'appelle.
            from p2is.outils.decrypt_eboot import decrypt_prx_type2

            if log_fn: log_fn("  Decryptage natif de l'EBOOT...", "info")
            try:
                eboot_dec_out.write_bytes(decrypt_prx_type2(out_eboot.read_bytes()))
                if log_fn: log_fn("  EBOOT decrypte avec succes en EBOOT_DECRYPTED.BIN.", "ok")
            except Exception as e:
                if log_fn: log_fn(f"  Echec du decryptage de l'EBOOT : {e}", "error")

    return str(out_cpk)


def extract_cpk_files_auto(cpk_path: str, out_dir: Path, log_fn=None):
    """Extrait le contenu du CPK.

    C'etait un `subprocess.run(["python", <chemin devine>, ...])` : le chemin se
    reconstruisait en remontant quatre dossiers, et `python` devait exister sous
    ce nom dans le PATH. L'outil vit maintenant dans le paquet, on l'appelle.
    """
    if log_fn:
        log_fn(f"Extraction automatique de {cpk_path}...", "info")
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        extract_cpk(str(cpk_path), str(out_dir))
    except Exception as e:
        if log_fn:
            log_fn(f"Erreur d'extraction CPK : {e}", "error")
        return False
    if log_fn:
        log_fn("Extraction terminée avec succès.", "ok")
    return True


# ── Extraction event.bin depuis CPK ──────────────────────────────────────────


def extract_event_from_cpk(cpk_path: str, out_dir: Path, log_fn) -> str:
    """Localise event.bin dans le CPK par recherche de TOC gzip. Mémorise l'offset."""
    if log_fn:
        log_fn("Lecture du CPK…", "info")
    cpk = open(cpk_path, "rb").read()
    if log_fn:
        log_fn(f"  Taille CPK : {len(cpk)//1024//1024} MB", "info")
    if log_fn:
        log_fn("  Recherche du TOC event.bin…", "info")
    best = -1
    idx = 0
    while idx < len(cpk) - 40:
        found = cpk.find(b"\x00\x10\x00\x00", idx)
        if found == -1:
            break
        if found % 4 != 0:
            idx = found + 1
            continue
        e0 = struct.unpack_from("<I", cpk, found + 4)[0]
        if not (0x20000 <= e0 <= 0x40000):
            idx = found + 1
            continue
        if found + e0 + 8 >= len(cpk):
            idx = found + 1
            continue
        gp = found + 0x1000
        if gp + 2 < len(cpk) and cpk[gp : gp + 2] == b"\x1f\x8b":
            best = found
            break
        valid = True
        pe = e0
        for k in range(1, 5):
            s = struct.unpack_from("<I", cpk, found + k * 8)[0]
            e = struct.unpack_from("<I", cpk, found + k * 8 + 4)[0]
            if s == 0:
                break
            if not (pe <= s <= pe + 0x100000) or not (s < e <= s + 0x100000):
                valid = False
                break
            pe = e
        if valid:
            best = found
            break
        idx = found + 1
    if best == -1:
        raise Exception(
            "Impossible de localiser event.bin dans le CPK automatiquement.\n→ Vérifie que l'ISO est bien l'originale (ULES01557)."
        )
    entries = []
    i = best
    while i + 8 <= len(cpk):
        s = struct.unpack_from("<I", cpk, i)[0]
        e = struct.unpack_from("<I", cpk, i + 4)[0]
        if s == 0:
            break
        if entries and s < entries[-1][1]:
            break
        if e > s + 0x500000:
            break
        entries.append((s, e))
        i += 8
    if not entries:
        raise Exception("TOC vide après parsing.")
    ev_size = entries[-1][1]
    if log_fn:
        log_fn(f"  {len(entries)} entrées TOC · taille = {ev_size} octets", "info")
    offs = load_offsets()
    offs["event_offset_in_cpk"] = best
    cii = offs.get("cpk_offset_in_iso", 0)
    offs["event_offset_in_iso"] = cii + best
    offs["event_size"] = ev_size
    save_offsets(offs)
    if log_fn:
        log_fn(f"  Offset dans l'ISO : 0x{cii+best:08X}", "info")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "event.bin"
    with open(out_path, "wb") as f:
        f.write(cpk[best : best + ev_size])
    if log_fn:
        log_fn(f"  event.bin sauvegardé ({ev_size} octets)", "ok")
    return str(out_path)


# ── Extraction scripts depuis event.bin ──────────────────────────────────────


def extract_scripts_from_event(event_path: str, out_dir: Path, log_fn) -> int:
    """Découpe event.bin en 399 scripts individuels (script_000.bin … script_398.bin)."""
    data = open(event_path, "rb").read()
    out_dir.mkdir(parents=True, exist_ok=True)
    if log_fn:
        log_fn(f"  event.bin : {len(data)} octets", "info")
    entries = []
    i = 0
    while i + 8 <= len(data):
        s = struct.unpack_from("<I", data, i)[0]
        e = struct.unpack_from("<I", data, i + 4)[0]
        if s == 0:
            break
        entries.append((s, e))
        i += 8
    entries = entries[:399]
    if log_fn:
        log_fn(f"  Extraction de {len(entries)} scripts…", "info")
    ok = skip = 0
    for idx, (start, end) in enumerate(entries):
        if end > len(data) or start >= end:
            skip += 1
            continue
        chunk = data[start:end]
        if chunk[:2] == b"\x1f\x8b":
            try:
                with gzip.open(io.BytesIO(chunk)) as gz:
                    chunk = gz.read()
            except Exception as eg:
                if log_fn:
                    log_fn(f"  script_{idx:03d} : erreur gzip ({eg})", "warn")
        with open(out_dir / f"script_{idx:03d}.bin", "wb") as f:
            f.write(chunk)
        ok += 1
        if idx % 50 == 0 and log_fn:
            log_fn(f"  script_{idx:03d}.bin ({len(chunk)} octets)", "info")
    if log_fn:
        log_fn(f"  {ok} scripts extraits, {skip} ignorés → {out_dir}", "ok")
    return ok


# ── Détection des dialogues ───────────────────────────────────────────────────


def scan_cpk_files(
    cpk_dir_str: str, out_dir: Path, log_fn=None, progress_fn=None
) -> dict:
    """Scanne les fichiers cibles dans cpk_files/ et extrait leurs dialogues en JSON."""
    cpk_dir = Path(cpk_dir_str)
    out_dir.mkdir(parents=True, exist_ok=True)
    fmap = {f.name.lower(): f for f in Path(cpk_dir_str).rglob("*") if f.is_file()}
    
    import fnmatch
    resolved_targets = set()
    for fname in fmap.keys():
        for pat in SCAN_TARGETS:
            if fnmatch.fnmatch(fname, pat.lower()):
                resolved_targets.add(fname)
    targets = sorted(resolved_targets)
    
    if log_fn:
        log_fn(f"Scan des fichiers de jeu ({len(targets)} trouvés)...", "head")
    total = []
    done = []
    offs = load_offsets()
    cpk_offset_in_iso = offs.get("cpk_offset_in_iso", 0)
    if not _bnp_offsets_look_valid(offs.get("bnp_offsets", {})):
        offs.pop("bnp_offsets", None)

    # FORCE RECALCULATION DU CACHE POUR CORRIGER LE BUG DES 12KB
    offs.pop("bnp_offsets", None)

    bnp_offsets = {}
    cpk_candidates2 = [
        cpk_dir.parent / "P2PT_ALL.cpk",
        cpk_dir / "P2PT_ALL.cpk",
    ]
    cpk_path = next((p for p in cpk_candidates2 if p.exists()), None)
    if cpk_path:
        bnp_offsets = _find_bnp_offsets_in_cpk(
            cpk_path, set(targets), cpk_offset_in_iso
        )
    if not bnp_offsets:
        iso_path_str = offs.get("iso_path", "")
        bnp_offsets = _find_bnp_offsets_in_iso(
            iso_path_str, cpk_dir, set(targets), cpk_offset_in_iso
        )
    for i, tname in enumerate(targets):
        if progress_fn:
            progress_fn((i + 1) / len(targets))
        fp = fmap.get(tname)
        if not fp:
            continue
        try:
            raw = open(fp, "rb").read()
        except:
            continue
        stem = fp.stem.lower()
        if stem in FICHIERS_LZ:
            n = scan_lz_bnp(raw, fp.stem, out_dir, log_fn)  # DNGSCN, P_DEMO (compressés)
        elif stem == "q00":
            n = scan_climax(raw, out_dir, log_fn)  # Climax Theater (extraction seule)
        else:
            n = scan_bnp_bin(raw, fp.stem, out_dir, log_fn)
        total.append(n)
        if n > 0:
            done.append(tname)
    if bnp_offsets:
        offs["bnp_offsets"] = bnp_offsets
        save_offsets(offs)
    if log_fn:
        log_fn(f"  Total : {sum(total)} dialogues dans {len(done)} fichiers", "ok")
    return {"total": sum(total), "files": done}


# ── Rebuild event.bin ─────────────────────────────────────────────────────────


def _parse_cpk_utf(data: bytes, offset: int) -> list:
    """Parse une table @UTF du CPK CRI (big-endian, header 32 bytes)."""
    if len(data) < offset + 32 or data[offset : offset + 4] != b"@UTF":
        return []
    try:
        base = offset + 8  # base pour rows/strings/data offsets
        rows_off = struct.unpack_from(">I", data, offset + 0x08)[0]
        strings_off = struct.unpack_from(">I", data, offset + 0x0C)[0]
        data_off = struct.unpack_from(">I", data, offset + 0x10)[0]
        num_cols = struct.unpack_from(">H", data, offset + 0x18)[0]
        row_stride = struct.unpack_from(">H", data, offset + 0x1A)[0]
        num_rows = struct.unpack_from(">I", data, offset + 0x1C)[0]
        str_base = base + strings_off
        data_base = base + data_off

        def read_str(pos):
            s = b""
            while pos < len(data) and data[pos]:
                s += bytes([data[pos]])
                pos += 1
            return s.decode("utf-8", "replace")

        def read_val(p, ftype):
            if ftype == 0x00:
                return data[p] if p < len(data) else 0, p + 1
            if ftype == 0x01:
                return struct.unpack_from(">b", data, p)[0], p + 1
            if ftype == 0x02:
                return struct.unpack_from(">H", data, p)[0], p + 2
            if ftype == 0x03:
                return struct.unpack_from(">h", data, p)[0], p + 2
            if ftype == 0x04:
                return struct.unpack_from(">I", data, p)[0], p + 4
            if ftype == 0x05:
                return struct.unpack_from(">i", data, p)[0], p + 4
            if ftype == 0x06:
                return struct.unpack_from(">Q", data, p)[0], p + 8
            if ftype == 0x07:
                return struct.unpack_from(">q", data, p)[0], p + 8
            if ftype == 0x08:
                return struct.unpack_from(">f", data, p)[0], p + 4
            if ftype == 0x0A:
                soff = struct.unpack_from(">I", data, p)[0]
                p += 4
                return read_str(str_base + soff), p
            if ftype == 0x0B:
                doff = struct.unpack_from(">I", data, p)[0]
                dsize = struct.unpack_from(">I", data, p + 4)[0]
                return None, p + 8
            return None, p

        fields = []
        fp = offset + 0x20
        for _ in range(num_cols):
            if fp + 5 > len(data):
                break
            flags = data[fp]
            fp += 1
            name_soff = struct.unpack_from(">I", data, fp)[0]
            fp += 4
            name = read_str(str_base + name_soff)
            ftype = flags & 0x0F
            storage = (flags >> 4) & 0x0F
            default = None
            if storage == 1:  # valeur constante (pas de données dans la row)
                default, fp = read_val(fp, ftype)
            fields.append((name, ftype, storage, default))

        rows = []
        rows_start = base + rows_off
        for i in range(num_rows):
            rp = rows_start + i * row_stride if row_stride else rows_start
            row = {}
            for name, ftype, storage, default in fields:
                if storage == 1:
                    row[name] = default
                elif storage in (3, 5):
                    val, rp = read_val(rp, ftype)
                    row[name] = val
            rows.append(row)
        return rows
    except Exception:
        return []


def _read_cpk_header(data: bytes, cpk_off: int = 0) -> dict:
    """Lit ContentOffset, TocOffset, TocSize depuis le CpkHeader @UTF."""
    if len(data) < cpk_off + 0x30 or data[cpk_off : cpk_off + 4] != b"CPK ":
        return {}
    utf_off = cpk_off + 0x10
    if data[utf_off : utf_off + 4] != b"@UTF":
        return {}
    try:
        base = utf_off + 8
        rows_off = struct.unpack_from(">I", data, utf_off + 0x08)[0]
        row_base = base + rows_off
        if row_base + 40 > len(data):
            return {}
        content_off = struct.unpack_from(">Q", data, row_base + 8)[0]
        content_sz = struct.unpack_from(">Q", data, row_base + 16)[0]
        toc_off = struct.unpack_from(">Q", data, row_base + 24)[0]
        toc_sz = struct.unpack_from(">Q", data, row_base + 32)[0]
        return {
            "ContentOffset": content_off,
            "ContentSize": content_sz,
            "TocOffset": toc_off,
            "TocSize": toc_sz,
        }
    except Exception:
        return {}


def _find_bnp_offsets_in_iso(
    iso_path: str, cpk_dir: Path, targets: set, cpk_offset_in_iso: int
) -> dict:
    """Cherche chaque BNP dans l'ISO directement par ses bytes caractéristiques."""
    if not iso_path or not Path(iso_path).exists():
        return {}
    result = {}
    fmap = {f.name.lower(): f for f in cpk_dir.rglob("*") if f.is_file()}
    try:
        with open(iso_path, "rb") as iso_f:
            iso_f.seek(0, 2)
            iso_size = iso_f.tell()
            search_start = cpk_offset_in_iso
            search_end = iso_size
            iso_f.seek(search_start)
            cpk_data = iso_f.read(search_end - search_start)
    except Exception:
        return {}
    used_positions = set()
    for tname in targets:
        fp = fmap.get(tname)
        if not fp:
            continue
        try:
            raw = open(fp, "rb").read()
        except Exception:
            continue
        signature = raw[:128]
        check_off = min(4096, len(raw) - 64)
        check_sig = raw[check_off : check_off + 64] if check_off > 0 else b""
        pos = -1
        search_from = 0
        while True:
            candidate = cpk_data.find(signature, search_from)
            if candidate == -1:
                break
            if candidate not in used_positions:
                if check_sig and check_off > 0:
                    if (
                        cpk_data[candidate + check_off : candidate + check_off + 64]
                        == check_sig
                    ):
                        pos = candidate
                        break
                    search_from = candidate + 1
                    continue
                else:
                    pos = candidate
                    break
            search_from = candidate + 1
        if pos == -1:
            pos = cpk_data.find(raw[:32])
        if pos == -1 or pos in used_positions:
            continue
        used_positions.add(pos)
        result[tname] = {
            "offset_in_cpk": pos,
            "offset_in_iso": search_start + pos,
            "size": len(raw),
        }
    return result


def _parse_cpk_toc_rows(toc_data: bytes, toc_utf_off: int) -> list:
    """Parse la table TOC réelle de ce CPK Atlus PSP."""
    if (
        len(toc_data) < toc_utf_off + 0x20
        or toc_data[toc_utf_off : toc_utf_off + 4] != b"@UTF"
    ):
        return []
    try:
        base = toc_utf_off + 8
        rows_off = struct.unpack_from(">I", toc_data, toc_utf_off + 0x08)[0]
        strings_off = struct.unpack_from(">I", toc_data, toc_utf_off + 0x0C)[0]
        row_stride = struct.unpack_from(">H", toc_data, toc_utf_off + 0x1A)[0]
        num_rows = struct.unpack_from(">I", toc_data, toc_utf_off + 0x1C)[0]
        str_base = base + strings_off
        rows_start = base + rows_off

        def read_str(pos):
            s = b""
            while pos < len(toc_data) and toc_data[pos]:
                s += bytes([toc_data[pos]])
                pos += 1
            return s.decode("utf-8", "replace")

        results = []
        for i in range(num_rows):
            rp = rows_start + i * row_stride
            if rp + 20 > len(toc_data):
                break
            name_off = struct.unpack_from(">I", toc_data, rp)[0]
            file_size = struct.unpack_from(">I", toc_data, rp + 4)[0]
            ext_size = struct.unpack_from(">I", toc_data, rp + 8)[0]
            file_off = struct.unpack_from(">I", toc_data, rp + 16)[0]
            fname = read_str(str_base + name_off)
            results.append(
                {
                    "FileName": fname,
                    "FileOffset": file_off,
                    "FileSize": file_size,
                    "ExtractSize": ext_size,
                    "RowOffset": rp,
                }
            )
        return results
    except Exception:
        return []


def _find_bnp_offsets_in_cpk(
    cpk_path: Path, targets: set, cpk_offset_in_iso: int
) -> dict:
    """Parse la table TOC du CPK pour trouver les offsets des BNP."""
    if not cpk_path.exists():
        return {}
    try:
        with open(cpk_path, "rb") as f:
            header = f.read(512)
        if header[:4] != b"CPK ":
            return {}
        hdr_info = _read_cpk_header(header, 0)
        toc_off = hdr_info.get("TocOffset")
        toc_size = hdr_info.get("TocSize")
        content_off = hdr_info.get("ContentOffset", 0) or 0
        if not toc_off or not toc_size:
            return {}
        with open(cpk_path, "rb") as f:
            f.seek(int(toc_off))
            toc_data = f.read(int(toc_size) + 64)
        toc_utf_off = None
        for probe in (16, 0, 8):
            if len(toc_data) > probe + 4 and toc_data[probe : probe + 4] == b"@UTF":
                toc_utf_off = probe
                break
        if toc_utf_off is None:
            return {}
        toc_rows = _parse_cpk_toc_rows(toc_data, toc_utf_off)
        result = {}
        for row in toc_rows:
            fname = (row.get("FileName") or "").lower()
            if any(fnmatch.fnmatch(fname, pat) for pat in targets):
                file_off = row.get("FileOffset")
                file_size = row.get("FileSize")
                ext_size = row.get("ExtractSize")
                rp = row.get("RowOffset")
                if file_off is None or file_size is None or ext_size is None:
                    continue
                # FileOffset est relatif au début de la TOC (TocOffset = 0x800),
                # pas au ContentOffset (0x3800) : avec 0x3800, F_BE, TM_EVE,
                # CD_SHOP et les MMAP étaient écrits 12 Ko trop loin.
                base = int(toc_off)
                abs_iso_off = cpk_offset_in_iso + base + file_off
                result[fname] = {
                    "offset_in_cpk": base + file_off,
                    "offset_in_iso": abs_iso_off,
                    "size": ext_size,
                    "stored_size": file_size,
                    "toc_row_iso_off": cpk_offset_in_iso + int(toc_off) + rp,
                    "toc_offset": base,
                }
        return result
    except Exception:
        return {}


def _bnp_offsets_look_valid(bnp_offsets: dict) -> bool:
    """Détecte un cache corrompu."""
    if not bnp_offsets:
        return False
    seen = {}
    for tname, meta in bnp_offsets.items():
        off = meta.get("offset_in_iso")
        if off in seen:
            return False
        seen[off] = tname
    return True


def rebuild_event_bin(
    orig_event: bytes, scripts_fr_dir: Path, log_fn, scripts_bin_dir: Path = None
) -> bytes:
    """Réinjecte les scripts traduits dans event.bin."""
    event = bytearray(orig_event)
    toc = []
    i = 0
    while i + 8 <= len(event):
        s = struct.unpack_from("<I", event, i)[0]
        e = struct.unpack_from("<I", event, i + 4)[0]
        if s == 0:
            break
        toc.append((s, e, i))
        i += 8
    patched = kept_orig = 0
    for idx, (start, end, tp) in enumerate(toc):
        fr = scripts_fr_dir / f"script_{idx:03d}_fr.bin"
        if not fr.exists():
            fr = scripts_fr_dir / f"script_{idx}_fr.bin"
        if fr.exists():
            sc = open(fr, "rb").read()
        elif scripts_bin_dir is not None:
            orig = scripts_bin_dir / f"script_{idx:03d}.bin"
            if not orig.exists():
                orig = scripts_bin_dir / f"script_{idx}.bin"
            if orig.exists():
                sc = open(orig, "rb").read()
                kept_orig += 1
            else:
                continue
        else:
            continue
        gz_buf = io.BytesIO()
        with gzip.GzipFile(
            filename=b"e0000.bin", mode="wb", fileobj=gz_buf, mtime=0
        ) as gz:
            gz.write(sc)
        new_gz = gz_buf.getvalue()
        if len(new_gz) > end - start:
            continue
        event[start : start + len(new_gz)] = new_gz
        event[start + len(new_gz) : end] = bytes((end - start) - len(new_gz))
        # Ne PAS modifier l'index de fin (tp+4) ! Le jeu a besoin que end - start
        # corresponde exactement à l'espace mémoire alloué, même s'il y a du padding !
        patched += 1
    return bytes(event)


# ── Rebuild ISO ───────────────────────────────────────────────────────────────


def update_iso_metadata(f, cpk_offset, new_end_offset, log_fn):
    """
    Hack de la taille de l'ISO et du CPK pour autoriser la lecture au-delà de la limite officielle.
    """
    if log_fn:
        log_fn("  [HACK] Application du hack ISO9660 et CPK Header...", "info")
    import struct

    try:
        new_size = new_end_offset - cpk_offset

        # 1. Le CPK Header n'a PAS besoin d'etre patche !
        # Le jeu lit sans probleme au-dela de sa propre ContentSize.
        # Patch ContentSize, EnabledPackedSize, ou EnabledDataSize fait saturer la RAM de la PSP et freeze au logo !

        # 2. Update Primary Volume Descriptor (PVD)
        f.seek(16 * 2048)
        pvd = bytearray(f.read(2048))
        if pvd[:7] == b"\x01CD001\x01":
            sectors = (new_end_offset + 2047) // 2048
            pvd[80:88] = struct.pack("<I", sectors) + struct.pack(">I", sectors)
            f.seek(16 * 2048)
            f.write(pvd)
        else:
            if log_fn:
                log_fn("  [ERREUR] PVD ISO9660 introuvable.", "err")

        # 3. Update Directory Entry for P2PT_ALL.CPK
        f.seek(0)
        iso_start = bytearray(f.read(2 * 1024 * 1024))
        iso_start_lower = bytearray(iso_start).lower()
        pos = 0
        found = 0
        while True:
            pos = iso_start_lower.find(b"p2pt_all.cpk", pos)
            if pos == -1:
                break
            rec_start = pos - 33
            if rec_start >= 0:
                rec_len = iso_start[rec_start]
                if rec_len >= 34:
                    f.seek(rec_start + 10)
                    f.write(struct.pack("<I", new_size))
                    f.write(struct.pack(">I", new_size))
                    found += 1
            pos += 1
        if found > 0:
            if log_fn:
                log_fn(
                    f"  [TOC PATCH] Limites ISO/CPK etendues virtuellement a {new_size//1024//1024} MB ({found} entrees) avec succes !",
                    "ok",
                )
        else:
            if log_fn:
                log_fn("  [ERREUR] Entree ISO9660 P2PT_ALL.CPK introuvable.", "err")

    except Exception as e:
        if log_fn:
            log_fn(f"  [ERREUR CRITIQUE] Echec du hack ISO9660: {e}", "err")


def rebuild_iso(
    iso_orig: str, event_data: bytes, out_iso: str, log_fn, enc_dir: str = None
) -> bool:
    import pathlib
    iso_p = pathlib.Path(iso_orig)
    offs = load_offsets()
    
    # --- Mode Dossier ---
    if iso_p.is_dir():
        if log_fn: log_fn("Reconstruction dans un dossier...", "info")
        cpk_path = iso_p / "PSP_GAME" / "USRDIR" / "pack" / "P2PT_ALL.cpk"
        if not cpk_path.exists():
            raise Exception("P2PT_ALL.cpk introuvable dans le dossier original.")
        
        shutil.copy(str(cpk_path), out_iso)
        
        cpk_off_in_iso = 0
        event_pos = offs.get("event_offset_in_cpk", -1)
        if event_pos == -1:
            raise Exception("Offset event.bin dans le CPK inconnu. Relance l'extraction.")
            
        with open(out_iso, "r+b") as f:
            if event_data:
                if log_fn: log_fn(f"  Patch event.bin a l'offset 0x{event_pos:08X} du CPK", "info")
                f.seek(event_pos)
                f.write(event_data)
            
            bnp_offsets = offs.get("bnp_offsets", {})
            if enc_dir and pathlib.Path(enc_dir).exists() and bnp_offsets:
                for bnp_name, offset_in_cpk in bnp_offsets.items():
                    src_bnp = pathlib.Path(enc_dir) / bnp_name
                    if src_bnp.exists():
                        data = src_bnp.read_bytes()
                        f.seek(offset_in_cpk)
                        f.write(data)
                        if log_fn: log_fn(f"  Injecte {bnp_name} a 0x{offset_in_cpk:08X}", "info")
        
        if log_fn: log_fn("Le fichier .cpk patche a ete cree a la place de l'ISO de sortie. Veuillez le renommer et le placer manuellement dans le jeu.", "warn")
        return True

    # --- Mode ISO ---
    pos = offs.get("event_offset_in_iso", -1)
    if pos != -1:
        with open(iso_orig, "rb") as f:
            f.seek(pos)
            import struct
            chk = struct.unpack("<I", f.read(4))[0]
        if chk != 0x1000:
            if log_fn:
                log_fn(
                    f"  Offset memorise invalide (0x{chk:x}), re-extraction necessaire.",
                    "warn",
                )
            pos = -1
    if pos == -1:
        raise Exception(
            "Offset event.bin inconnu. Relance l'Extraction du CPK (Etape A) pour le recalculer."
        )
    max_iso_offset = 0
    shutil.copy(iso_orig, out_iso)
    with open(out_iso, "r+b") as f:
        if event_data:
            if log_fn:
                log_fn(f"  event.bin a offset 0x{pos:08X}", "info")
            f.seek(pos)
            f.write(event_data)
        
        cpk_off_in_iso = offs.get("cpk_offset_in_iso", 0)

        # FORCE RECALCULATION DU CACHE
        offs.pop("bnp_offsets", None)

        bnp_offsets = offs.get("bnp_offsets", {})
        if not bnp_offsets and enc_dir:
            work_dir = Path(enc_dir).parent
            iso_orig_path = offs.get("iso_path", "")
            cpk_candidates = [
                work_dir / "P2PT_ALL.cpk",
                Path(enc_dir) / "P2PT_ALL.cpk",
                (
                    Path(iso_orig_path).parent / "P2PT_ALL.cpk"
                    if iso_orig_path
                    else Path("nonexistent")
                ),
            ]
            cpk_path = next((p for p in cpk_candidates if p.exists()), None)
            if cpk_path:
                bnp_offsets = _find_bnp_offsets_in_cpk(
                    cpk_path, set(SCAN_TARGETS), cpk_off_in_iso
                )
            if not bnp_offsets:
                cpk_files_dir = next(
                    (
                        p
                        for p in [work_dir / "cpk_files", Path(enc_dir) / "cpk_files"]
                        if p.exists()
                    ),
                    work_dir,
                )
                bnp_offsets = _find_bnp_offsets_in_iso(
                    iso_orig_path, cpk_files_dir, set(SCAN_TARGETS), cpk_off_in_iso
                )
        if bnp_offsets:
            offs["bnp_offsets"] = bnp_offsets
            save_offsets(offs)
            if log_fn:
                log_fn(f"  {len(bnp_offsets)} BNP localisés ✓", "info")
        else:
            if log_fn:
                log_fn(
                    "  ⚠ BNP introuvables dans l'ISO : MMAP/F_BE non injectés", "warn"
                )
        if enc_dir and bnp_offsets:
            enc = Path(enc_dir)
            bnp_files = [
                ("CD_SHOP.BIN", "cd_shop.bin"),
                ("F_BE.BNP", "f_be.bnp"),
                ("TM_EVE.BNP", "tm_eve.bnp"),
                ("DNGSCN.BNP", "dngscn.bnp"),
                ("P_DEMO.BNP", "p_demo.bnp"),
                ("MMAP01.BNP", "mmap01.bnp"),
                ("MMAP02.BNP", "mmap02.bnp"),
                ("MMAP03.BNP", "mmap03.bnp"),
                ("MMAP04.BNP", "mmap04.bnp"),
                ("MMAP05.BNP", "mmap05.bnp"),
                ("MMAP06.BNP", "mmap06.bnp"),
            ]
            for fn_enc, fn_key in bnp_files:
                enc_path = enc / fn_enc
                if not enc_path.exists():
                    continue
                meta = bnp_offsets.get(fn_key) or bnp_offsets.get(fn_key.upper())
                if not meta:
                    if log_fn:
                        log_fn(f"  ⚠ {fn_enc} : offset introuvable dans la TOC", "warn")
                    continue
                iso_off = meta["offset_in_iso"]
                extract_size = meta["size"]  # taille réelle décompressée attendue
                stored_size = meta.get(
                    "stored_size", extract_size
                )  # espace réellement alloué dans le CPK
                new_data = open(enc_path, "rb").read()

                # HACK SALVATEUR : On désactive la recompression CRILAYLA expérimentale qui corrompt le jeu.
                # Si le fichier original était compressé, on va forcer le moteur du jeu (CRI) à le lire
                # en format non-compressé (BRUT) en écrivant FileSize == ExtractSize dans la TOC.
                needs_compression = stored_size < extract_size
                if needs_compression:
                    if len(new_data) != extract_size:
                        if log_fn:
                            log_fn(
                                f"  ⚠ {fn_enc} : taille décodée ({len(new_data)}) ≠ "
                                f"taille attendue ({extract_size}), ignoré",
                                "warn",
                            )
                        continue
                    if log_fn:
                        log_fn(
                            f"  [INFO] Traitement de {fn_enc} sans recompression...",
                            "info",
                        )

                    compressed = (
                        new_data  # Pas de compression ! On garde les données brutes.
                    )

                    if len(compressed) > stored_size:
                        if fn_enc.upper() == "F_BE.BNP":
                            if log_fn:
                                log_fn(f"  [+] [INTERDIT] {fn_enc} est trop volumineux et le LBA hack est INTERDIT pour ce fichier. Crash Philémon evité !", "err")
                            continue
                            
                        if log_fn:
                            log_fn(
                                f"  [+] [TOC PATCH] {fn_enc} est trop volumineux ({len(compressed)} > {stored_size}), deplacement a la FIN de l'ISO !",
                                "ok",
                            )
                        f.seek(0, 2)  # EOF
                        padding = (2048 - (f.tell() % 2048)) % 2048
                        if padding:
                            f.write(b"\x00" * padding)

                        iso_off = f.tell()  # NOUVEL OFFSET DE FIN
                        new_file_off = iso_off - (cpk_off_in_iso + meta.get("toc_offset", 0x800))

                        # Met a jour FileOffset dans la TOC (U32 a toc_row_off + 16 ! PAS U64 a +12 !)
                        toc_row_off = meta.get("toc_row_iso_off")
                        if toc_row_off:
                            f.seek(toc_row_off + 16)
                            f.write(struct.pack(">I", new_file_off))

                            # PATCH MAJEUR : On met à jour la limite de lecture du CPK (ContentSize)
                            # Sinon, le jeu refuse de lire les fichiers au-delà de 254 Mo (écran noir)
                            new_content_size = new_file_off + len(compressed)
                            f.seek(cpk_off_in_iso)
                            cpk_header = f.read(512)
                            utf_off = 0x10
                            base = utf_off + 8
                            rows_off = struct.unpack_from(
                                ">I", cpk_header, utf_off + 0x08
                            )[0]
                            row_base = base + rows_off
                            old_content_size = struct.unpack_from(
                                ">Q", cpk_header, row_base + 16
                            )[0]

                            if new_content_size > old_content_size:
                                f.seek(cpk_off_in_iso + row_base + 16)
                                f.write(struct.pack(">Q", new_content_size))
                                if log_fn:
                                    log_fn(
                                        f"  [+] [TOC PATCH] ContentSize reculé de {old_content_size//1024//1024}MB à {new_content_size//1024//1024}MB",
                                        "ok",
                                    )

                        stored_size = len(
                            compressed
                        )  # On leve la limite pour la suite du script
                        max_iso_offset = max(max_iso_offset, iso_off + stored_size)

                    # IMPORTANT: On ne padde plus ! On écrit le flux compressé nu.
                    # Le padding causait un crash sur console à cause du bounds check strict.
                    write_data = compressed
                else:
                    if len(new_data) > stored_size:
                        if log_fn:
                            log_fn(
                                f"  ⚠ {fn_enc} trop grand ({len(new_data)} > {stored_size}), ignoré",
                                "warn",
                            )
                        continue
                    write_data = new_data

                f.seek(iso_off)
                f.write(write_data)

                # Fichiers non compressés ou trop courts : on nettoie les restes avec des zéros
                # (uniquement derrière le fichier, là où le jeu ne les lira pas)
                if len(write_data) < stored_size:
                    f.write(b"\x00" * (stored_size - len(write_data)))

                # MAGIE NOIRE : Mise à jour de la TOC de l'ISO en direct
                # Si on a l'offset exact de la taille du fichier dans la TOC
                toc_row_off = meta.get("toc_row_iso_off")
                if toc_row_off:
                    f.seek(toc_row_off + 4)  # FileSize
                    f.write(struct.pack(">I", len(write_data)))
                    f.seek(toc_row_off + 8)  # ExtractSize
                    f.write(struct.pack(">I", len(new_data)))

                    if log_fn:
                        log_fn(
                            f"  [TOC] Mise a jour de la table a l'adresse 0x{toc_row_off:08X} (Nouveau FileSize: {len(write_data)}, ExtractSize: {len(new_data)})",
                            "info",
                        )
                if log_fn:
                    log_fn(
                        f"  [>] INJECTION de {fn_enc} -> offset 0x{iso_off:08X} ({len(write_data)} / {stored_size} bytes) terminee.",
                        "info",
                    )

        if max_iso_offset > 0:
            f.seek(0, 2)
            rem = f.tell() % 2048
            if rem != 0:
                f.write(b"\x00" * (2048 - rem))
            update_iso_metadata(f, cpk_off_in_iso, f.tell(), log_fn)

        # --- Injection EBOOT_MODIFIED.BIN ---
        if enc_dir:
            eboot_mod = Path(enc_dir).parent / "EBOOT_MODIFIED.BIN"
            if eboot_mod.exists():
                try:
                    import pycdlib
                    cd = pycdlib.PyCdlib()
                    cd.open(iso_orig)
                    try:
                        r = cd.get_record(iso_path='/PSP_GAME/SYSDIR/EBOOT.BIN;1')
                    except:
                        r = cd.get_record(iso_path='/PSP_GAME/SYSDIR/EBOOT.BIN')
                    
                    # Ensure compatibility with different versions of pycdlib
                    loc = None
                    if hasattr(r, 'extent_location'):
                        if callable(r.extent_location):
                            loc = r.extent_location()
                        else:
                            loc = r.extent_location
                            
                    eboot_offset = loc * 2048 if loc else 0
                    eboot_size = r.get_data_length()
                    cd.close()
                    
                    if eboot_offset > 0:
                        f.seek(eboot_offset)
                        data = eboot_mod.read_bytes()
                        # Pad data to original eboot_size to prevent garbage at end
                        if len(data) < eboot_size:
                            data += b'\0' * (eboot_size - len(data))
                        elif len(data) > eboot_size:
                            data = data[:eboot_size]
                        f.write(data)
                        if log_fn: log_fn(f"  [>] INJECTION de EBOOT.BIN -> offset 0x{eboot_offset:08X} ({len(data)} bytes) terminee.", "ok")
                except Exception as e:
                    if log_fn: log_fn(f"  [!] Erreur lors de l'injection de l'EBOOT : {e}", "err")

    sz = Path(out_iso).stat().st_size // 1024 // 1024
    if log_fn:
        log_fn(f"  [V] ISO modifiee generee avec succes : {out_iso} ({sz} MB)", "ok")
    return True


# ── Encodage BNP (MMAP01-06, CD_SHOP) ────────────────────────────────────────
