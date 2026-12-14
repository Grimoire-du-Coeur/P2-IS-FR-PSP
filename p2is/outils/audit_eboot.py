import glob
import json
import os
import sys

# Amorce : `python p2is/outils/audit_eboot.py` ne met pas la racine du depot dans
# sys.path, contrairement a `python -m p2is.outils.audit_eboot`.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from p2is.parsers.eboot_parser import encode_string  # noqa: E402


def audit():
    # Racine du dépôt (le chemin était écrit en dur pour la machine d'un contributeur)
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    pattern = os.path.join(repo_dir, "traduction", "EBOOT_decoupe", "EBOOT_Part*.json")
    files = sorted(glob.glob(pattern))
    
    total_entries = 0
    empty_entries = 0
    translated_entries = 0
    current_overflows = 0
    
    for fpath in files:
        fname = os.path.basename(fpath)
        with open(fpath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        f_empty = 0
        f_trans = 0
        f_ovf = 0
        for entry in data:
            total_entries += 1
            orig = entry.get('texte_orig', '')
            fr = entry.get('texte_fr', '')
            slot = entry.get('slot_size', 0)
            if not fr.strip():
                empty_entries += 1
                f_empty += 1
            else:
                translated_entries += 1
                f_trans += 1
                enc_len = len(encode_string(fr.replace('[SP]', '\u3000')))
                if enc_len > slot:
                    current_overflows += 1
                    f_ovf += 1
                    print(f"[{fname}] ID {entry['id']} OVERFLOW: {enc_len} > {slot}")
                    print(f"   Orig: {orig}")
                    print(f"   FR  : {fr}")
        print(f"{fname}: {len(data)} total, {f_trans} translated, {f_empty} empty, {f_ovf} overflows")
        
    print("=" * 60)
    print(f"TOTAL: {total_entries} entries, {translated_entries} translated, {empty_entries} empty, {current_overflows} overflows")

if __name__ == '__main__':
    audit()

