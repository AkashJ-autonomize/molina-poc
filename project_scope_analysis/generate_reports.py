import os
import json
import collections
from typing import Dict, List, Set, Any
import pandas as pd

def analyze_outputs(output_dir: str, report_dir: str):
    print(f"Analyzing outputs in: {output_dir}")
    if not os.path.exists(output_dir):
        print("Output directory not found.")
        return
    
    if not os.path.exists(report_dir):
        os.makedirs(report_dir)
        print(f"Created report directory: {report_dir}")

    # Aggregators
    total_files = 0
    all_forms: List[str] = []
    form_occurrence_by_file: Dict[str, List[str]] = collections.defaultdict(list) # form_name -> [filenames]
    
    file_qualities: List[Dict[str, Any]] = [] # {filename, quality, pages, time}
    
    # Form -> Field Schema Analysis
    form_fields_schema: Dict[str, Dict[str, Dict[str, Any]]] = collections.defaultdict(dict)

    json_files = [f for f in os.listdir(output_dir) if f.endswith(".json")]
    total_files = len(json_files)

    for jf in json_files:
        path = os.path.join(output_dir, jf)
        try:
            with open(path, 'r') as f:
                data = json.load(f)
            
            if "document_analysis" in data:
                doc_data = data["document_analysis"]
                meta = data.get("metadata", {})
            else:
                doc_data = data
                meta = {}

            # 1. File Quality
            quality = doc_data.get("quality_check", {}).get("file_quality", "Unknown")
            page_count = meta.get("page_count", "N/A")
            elapsed = meta.get("elapsed_time", "N/A")
            total_fields = doc_data.get("total_fields_in_file", 0)
            
            file_qualities.append({
                "Filename": jf,
                "Quality": quality,
                "Page Count": page_count,
                "Processing Time (s)": elapsed,
                "Total Fields": total_fields
            })

            # 2. Forms Analysis
            forms_list = doc_data.get("forms_list", [])
            current_file_forms = set()
            for form_entry in forms_list:
                fname = form_entry.get("form", "Unknown Form")
                all_forms.append(fname)
                current_file_forms.add(fname)
            
            for fname in current_file_forms:
                form_occurrence_by_file[fname].append(jf)

            # 3. Fields Analysis
            fields_extraction = doc_data.get("fields_extraction", [])
            for form_audit in fields_extraction:
                fname = form_audit.get("form_name", "Unknown Form")
                fields = form_audit.get("fields", [])
                
                if fname not in form_fields_schema:
                    form_fields_schema[fname] = {}
                
                for field in fields:
                    if isinstance(field, str):
                        label = field
                        is_checkbox = False
                        opt_count = 0
                    elif isinstance(field, dict):
                        label = field.get("label", "Unknown Label")
                        options = field.get("options", [])
                        is_checkbox = isinstance(options, list) and len(options) > 0
                        opt_count = len(options) if is_checkbox else 0
                    else:
                        continue 

                    if label not in form_fields_schema[fname]:
                        form_fields_schema[fname][label] = {
                            "count": 0,
                            "is_checkbox": is_checkbox,
                            "max_options": opt_count
                        }
                    
                    stats = form_fields_schema[fname][label]
                    stats["count"] += 1
                    if is_checkbox:
                        stats["is_checkbox"] = True
                    stats["max_options"] = max(stats["max_options"], opt_count)

        except Exception as e:
            print(f"Error parsing {jf}: {e}")

    # --- DATAFRAME CONSTRUCTION ---
    
    # 1. Summary Stats (Global Metrics)
    total_fields_list = [entry["Total Fields"] for entry in file_qualities]
    processing_times = [entry["Processing Time (s)"] for entry in file_qualities if isinstance(entry["Processing Time (s)"], (int, float))]
    
    summary_data = [{
        "Metric": "Total Files Processed",
        "Value": total_files
    }, {
        "Metric": "Total Unique Forms Found",
        "Value": len(form_occurrence_by_file)
    }, {
        "Metric": "Average Fields per PDF",
        "Value": round(sum(total_fields_list) / len(total_fields_list), 2) if total_fields_list else 0
    }, {
        "Metric": "Average Processing Time (s)",
        "Value": round(sum(processing_times) / len(processing_times), 2) if processing_times else 0
    }]
    df_summary = pd.DataFrame(summary_data)

    # 2. Quality Analysis (Grouped) -- For Filtered Excel
    df_raw_quality = pd.DataFrame(file_qualities)
    # Ensure numeric columns for aggregation
    df_raw_quality["Processing Time (s)"] = pd.to_numeric(df_raw_quality["Processing Time (s)"], errors='coerce')
    df_raw_quality["Page Count"] = pd.to_numeric(df_raw_quality["Page Count"], errors='coerce')
    
    # Group by Quality
    df_quality_agg = df_raw_quality.groupby("Quality").agg(
        Files_Count=('Filename', 'count'),
        Avg_Processing_Time=('Processing Time (s)', 'mean'),
        # Avg_Page_Count=('Page Count', 'mean')
    ).reset_index()
    
    # Add percentage
    df_quality_agg["% of Total Files"] = (df_quality_agg["Files_Count"] / total_files * 100).map("{:.1f}%".format)
    # Reorder columns per request
    df_quality_agg = df_quality_agg[["Quality", "Files_Count", "% of Total Files", "Avg_Processing_Time"]]
    df_quality_agg["Avg_Processing_Time"] = df_quality_agg["Avg_Processing_Time"].round(2)

    # 3. Forms Scope (Base) -- For Overall Excel
    scope_data = []
    sorted_forms = sorted(form_occurrence_by_file.items(), key=lambda item: len(item[1]), reverse=True)
    for fname, files in sorted_forms:
        count = len(files)
        percentage = (count / total_files * 100) if total_files > 0 else 0
        scope_data.append({
            "Form Name": fname,
            "Files with this Form": count,
            "Total Files Processed": total_files,
            "Frequency (%)": f"{percentage:.1f}%"
        })
    df_scope = pd.DataFrame(scope_data)

    # 4. Filtered Forms Scope -- For Filtered Excel (Count >= 20)
    # Note: If no forms have >= 20, this might be empty.
    df_filtered_scope = df_scope[df_scope['Files with this Form'] >= 20].copy()

    # 5. File Quality Detail -- For Overall Excel
    df_quality_detail = df_raw_quality[["Filename", "Quality", "Page Count", "Processing Time (s)", "Total Fields"]]

    # 6. Fields Analysis -- For Both Excels
    fields_data = []
    for fname in sorted(form_fields_schema.keys()):
        fields_dict = form_fields_schema[fname]
        for label in sorted(fields_dict.keys()):
            stats = fields_dict[label]
            f_type = "Checkbox/Radio" if stats["is_checkbox"] else "Text/Simple"
            fields_data.append({
                "Form Name": fname,
                "Field Label": label,
                "Detected Type": f_type,
                "Max Options Count": stats["max_options"],
                "Field Frequency in Form": stats["count"]
            })
    df_fields = pd.DataFrame(fields_data)

    # --- EXCEL EXPORT 1: OVERALL PROJECT SCOPE ---
    overall_path = os.path.join(report_dir, "overall_project_scope.xlsx")
    print(f"Writing to {overall_path}...")
    try:
        with pd.ExcelWriter(overall_path, engine='openpyxl') as writer:
            df_scope.to_excel(writer, sheet_name='Form Scope', index=False)
            df_quality_detail.to_excel(writer, sheet_name='File Quality Details', index=False)
            df_fields.to_excel(writer, sheet_name='Field Analysis', index=False)
            _adjust_widths(writer)
    except Exception as e:
        print(f"Error writing Overall Excel: {e}")

    # --- EXCEL EXPORT 2: FILTERED PROJECT SCOPE ---
    filtered_path = os.path.join(report_dir, "filtered_project_scope.xlsx")
    print(f"Writing to {filtered_path}...")
    try:
        with pd.ExcelWriter(filtered_path, engine='openpyxl') as writer:
            df_filtered_scope.to_excel(writer, sheet_name='General Form Scope', index=False)
            df_quality_agg.to_excel(writer, sheet_name='General Quality Analysis', index=False)
            df_summary.to_excel(writer, sheet_name='Summary Stats', index=False) # "Avg number of fields per pdf" tab name usually short
            df_fields.to_excel(writer, sheet_name='Field Analysis', index=False)
            _adjust_widths(writer)
    except Exception as e:
        print(f"Error writing Filtered Excel: {e}")

    print("Report generation complete.")

def _adjust_widths(writer):
    """Helper to auto-adjust column widths"""
    for sheet in writer.sheets.values():
        for column in sheet.columns:
            try:
                length = max(len(str(cell.value)) for cell in column)
                sheet.column_dimensions[column[0].column_letter].width = min(length + 2, 50)
            except:
                pass


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    output_directory = os.path.join(base_dir, "output")
    reports_directory = os.path.join(base_dir, "reports")
    
    analyze_outputs(output_directory, reports_directory)
