import json
import os
import difflib
from typing import Dict, Any

def load_json_safe(path: str) -> Dict[str, Any]:
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except UnicodeDecodeError:
        try:
            with open(path, 'r', encoding='cp1252') as f:
                return json.load(f)
        except Exception:
             with open(path, 'r', encoding='latin-1') as f:
                return json.load(f)

class ComparisonStats:
    def __init__(self):
        self.total_fields = 0
        self.exact_matches = 0
        self.fuzzy_matches = 0
        self.mismatches = 0
        self.missing_in_output = 0
        self.extra_in_output = 0
        self.text_similarity_sum = 0.0
        self.text_comparison_count = 0
        self.issues = []  # List of dicts for structured error logging

    def get_accuracy(self) -> float:
        if self.total_fields == 0:
            return 0.0
        valid_matches = self.exact_matches + self.fuzzy_matches
        denominator = self.total_fields 
        return (valid_matches / denominator) * 100 if denominator > 0 else 100.0

    def get_avg_text_sim(self) -> float:
        return (self.text_similarity_sum / self.text_comparison_count * 100) if self.text_comparison_count > 0 else 100.0

def normalize_string(s: str) -> str:
    if s is None:
        return ""
    return str(s).strip().lower()

def calculate_similarity(s1: str, s2: str) -> float:
    if s1 is None and s2 is None:
        return 1.0
    if s1 is None or s2 is None:
        return 0.0
    return difflib.SequenceMatcher(None, normalize_string(str(s1)), normalize_string(str(s2))).ratio()

def recursive_compare(gt_obj: Any, out_obj: Any, path: str, stats: ComparisonStats):
    # 1. Lists
    if isinstance(gt_obj, list):
        if not isinstance(out_obj, list):
            stats.issues.append({
                "type": "Type Mismatch",
                "path": path,
                "expected": "List",
                "got": type(out_obj).__name__
            })
            return
        
        # Map output items
        out_map = {}
        unmatched_out_indices = set(range(len(out_obj)))
        item_key = None
        
        if len(gt_obj) > 0:
            sample = gt_obj[0]
            if isinstance(sample, dict):
                if "page_number" in sample: item_key = "page_number"
                elif "heading" in sample: item_key = "heading"
                elif "label" in sample: item_key = "label"
        
        if item_key:
            for idx, item in enumerate(out_obj):
                if isinstance(item, dict) and item_key in item:
                    key_val = item[item_key]
                    if isinstance(key_val, str):
                        key_val = normalize_string(key_val)
                    out_map[key_val] = idx
        
        for i, gt_item in enumerate(gt_obj):
            match_idx = -1
            if item_key:
                key_val = gt_item.get(item_key)
                if isinstance(key_val, str):
                    key_val = normalize_string(key_val)
                if key_val in out_map:
                    match_idx = out_map[key_val]
            else:
                if i < len(out_obj):
                    match_idx = i

            if match_idx != -1:
                unmatched_out_indices.discard(match_idx)
                recursive_compare(gt_item, out_obj[match_idx], f"{path}[{i}]", stats)
            else:
                stats.missing_in_output += 1
                if isinstance(gt_item, dict) and "value" in gt_item:
                    stats.total_fields += 1
                    label_val = gt_item.get("label", "Unknown Label")
                    stats.issues.append({
                        "type": "Missing Field",
                        "label": label_val,
                        "actual": gt_item.get("value"),
                        "predicted": "Not Found",
                        "path": f"{path}[{i}]"
                    })

    # 2. Dictionaries
    elif isinstance(gt_obj, dict):
        if not isinstance(out_obj, dict):
            stats.issues.append({
                "type": "Type Mismatch",
                "label": gt_obj.get("label", "N/A"),
                "actual": "Dict",
                "predicted": type(out_obj).__name__,
                "path": path
            })
            return

        # Compare Field Values
        if "value" in gt_obj:
            stats.total_fields += 1
            gt_val = gt_obj.get("value")
            out_val = out_obj.get("value")
            label_val = gt_obj.get("label", "Unknown Label")
            
            sim = calculate_similarity(gt_val, out_val)
            stats.text_similarity_sum += sim
            stats.text_comparison_count += 1
            
            # Check numeric integrity for fuzzy matches
            gt_digits = "".join(filter(str.isdigit, str(gt_val))) if gt_val else ""
            out_digits = "".join(filter(str.isdigit, str(out_val))) if out_val else ""
            has_digits = bool(gt_digits) or bool(out_digits)
            digits_match = (gt_digits == out_digits)
            
            if sim == 1.0:
                stats.exact_matches += 1
            elif sim >= 0.8:
                # Fuzzy Range: Enforce strict digit matching
                if has_digits and not digits_match:
                    # High similarity but numbers differ -> Mismatch
                    stats.mismatches += 1
                    stats.issues.append({
                        "type": "Value Mismatch (Numeric)",
                        "label": label_val,
                        "actual": gt_val,
                        "predicted": out_val,
                        "path": path,
                        "similarity": round(sim, 2)
                    })
                else:
                    # No digits involved OR digits match -> Valid Fuzzy Match
                    stats.fuzzy_matches += 1
                    # Do not log valid matches to 'issues' list to keep error report clean
            else:
                stats.mismatches += 1
                stats.issues.append({
                    "type": "Value Mismatch",
                    "label": label_val,
                    "actual": gt_val,
                    "predicted": out_val,
                    "path": path,
                    "similarity": round(sim, 2)
                })

            if "is_selected" in gt_obj:
                 if gt_obj["is_selected"] != out_obj.get("is_selected"):
                    stats.mismatches += 1
                    stats.issues.append({
                        "type": "Flag Mismatch",
                        "label": label_val,
                        "actual": gt_obj["is_selected"],
                        "predicted": out_obj.get("is_selected"),
                        "path": f"{path}.is_selected"
                    })
        
        for key, val in gt_obj.items():
            if key in ["value", "label", "heading", "page_number", "is_selected", "is_signature", "type"]:
                continue
            if key in out_obj:
                recursive_compare(val, out_obj[key], f"{path}.{key}", stats)
            elif isinstance(val, (list, dict)) and len(val) > 0:
                recursive_compare(val, [], f"{path}.{key}", stats)

def validate_file(gt_path: str, out_path: str) -> ComparisonStats:
    stats = ComparisonStats()
    try:
        gt_data = load_json_safe(gt_path)
        out_data = load_json_safe(out_path)
        recursive_compare(gt_data.get("pages", []), out_data.get("pages", []), "pages", stats)
    except Exception as e:
        stats.issues.append({"type": "Critical Error", "path": "root", "got": str(e)})
    return stats

def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    gt_dir = os.path.join(base_dir, "ground_truth")
    out_dir = os.path.join(base_dir, "output")
    validation_dir = os.path.join(base_dir, "validation")
    
    gt_files = {f for f in os.listdir(gt_dir) if f.endswith(".json")}
    out_files = {f for f in os.listdir(out_dir) if f.endswith(".json")}
    common_files = gt_files.intersection(out_files)
    
    summary_lines = []
    all_errors = {}
    
    summary_lines.append("=" * 80)
    summary_lines.append(f"VALIDATION SUMMARY REPORT - {len(common_files)} Files Processed")
    summary_lines.append("=" * 80 + "\n")
    
    total_files = 0
    aggregate_acc = 0.0
    
    for filename in sorted(common_files):
        print(f"Processing {filename}...")
        gt_path = os.path.join(gt_dir, filename)
        out_path = os.path.join(out_dir, filename)
        
        stats = validate_file(gt_path, out_path)
        acc = stats.get_accuracy()
        
        total_files += 1
        aggregate_acc += acc
        
        summary_lines.append(f"File: {filename}")
        summary_lines.append(f"  Accuracy: {acc:.2f}%")
        summary_lines.append(f"  Text Fidelity: {stats.get_avg_text_sim():.2f}%")
        summary_lines.append(f"  Stats: Total: {stats.total_fields} | Exact: {stats.exact_matches} | Wrong: {stats.mismatches} | Missing: {stats.missing_in_output}")
        summary_lines.append("-" * 50)
        
        if stats.issues:
            all_errors[filename] = stats.issues

    if total_files > 0:
        avg_acc = aggregate_acc / total_files
        summary_lines.append(f"\nOVERALL AVERAGE ACCURACY: {avg_acc:.2f}%")
    
    # Write artifacts
    report_path = os.path.join(validation_dir, "summary_report.txt")
    error_path = os.path.join(validation_dir, "error_details.json")
    
    with open(report_path, "w") as f:
        f.write("\n".join(summary_lines))
        
    with open(error_path, "w") as f:
        json.dump(all_errors, f, indent=2)
        
    print(f"\nValidation Complete.")
    print(f"Summary Report: {report_path}")
    print(f"Error Details: {error_path}")

if __name__ == "__main__":
    main()