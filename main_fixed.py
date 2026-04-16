from tkinter import Tk
from tkinter.filedialog import askopenfilename
import pandas as pd
import re
import csv

# Global variable to store current file path
current_file_path = None


def strip_parentheses(text):
    # return re.sub(r'\s*\(.*?\)\s*', '', text)
    return re.sub(r"[(],[)]", "", text)


def skip_line_starting_with_at(line_number, file_path=None):
    """
    Read the actual line to check if it starts with '@'
    This approach reads the file to check each line
    """
    global current_file_path
    if file_path is None:
        file_path = current_file_path

    try:
        with open(file_path, "r") as f:
            lines = f.readlines()
            if line_number < len(lines):
                line = lines[line_number].strip()
                return line.startswith("@")
    except:
        pass
    return False


def process_row_with_index_and_data(row, index):
    """
    Function that receives both the row data and its index
    row: pandas Series containing the row data
    index: the row index/number
    """
    first_col = str(row.iloc[0]) if len(row) > 0 else "empty"
    second_col = str(row.iloc[1]) if len(row) > 1 else "N/A"
    print(f"Row {index}: Code='{first_col}' | Description='{second_col}'")

    # Example: Apply your custom logic here
    # You can access any column: row.iloc[n] or row['column_name']
    # You can use the index: index

    return row  # Return the row (optionally modified)


def open_file_dialog():
    Tk().withdraw()  # Hide the root window
    file_path = askopenfilename(
        title="Select a CSV file", filetypes=[("FLD files", "*.fld")]
    )
    return file_path


def read_file(file_path, process_rows=True, show_info=True, columns_only=None):
    """Read FLD file and return DataFrame, optionally processing rows

    Args:
        file_path: Path to the FLD file
        process_rows: Whether to process each row with the custom function
        show_info: Whether to display DataFrame info
        columns_only: List of column names/indices to load (for memory efficiency)
    """
    if not file_path:
        print("No file selected.")
        return pd.DataFrame()  # Return empty DataFrame

    global current_file_path
    current_file_path = file_path

    try:
        # First, read without usecols to check for duplicate columns
        # Handle field count mismatch between header (214) and data (216)
        df = pd.read_csv(
            file_path,
            sep="|",  # Your file is pipe-delimited
            header=0,
            skiprows=lambda x: skip_line_starting_with_at(x),
            quoting=csv.QUOTE_NONE,  # Don't interpret quotes specially
            encoding="utf-8",
            on_bad_lines="skip",  # Skip problematic lines instead of failing
            usecols=range(214)  # Only read first 214 columns to match header
        )

        # Check for duplicate column names and fix them
        if len(df.columns) != len(set(df.columns)):
            print(f"Warning: Found duplicate column names in {file_path}")
            # Find duplicates
            column_counts = {}
            new_columns = []
            for col in df.columns:
                if col in column_counts:
                    column_counts[col] += 1
                    new_col = f"{col}_{column_counts[col]}"
                    print(f"  Renaming duplicate column '{col}' to '{new_col}'")
                    new_columns.append(new_col)
                else:
                    column_counts[col] = 0
                    new_columns.append(col)
            df.columns = new_columns

        # Select only requested columns if specified
        if columns_only:
            available_cols = list(df.columns)
            print(f"Available columns: {len(available_cols)}")
            if show_info:
                print(f"First 10 available columns: {available_cols[:10]}")

            # Check which requested columns exist
            missing_cols = [col for col in columns_only if col not in available_cols]
            if missing_cols:
                print(f"Warning: These requested columns were not found:")
                for col in missing_cols:
                    print(f"  - '{col}'")

            # Keep only columns that exist
            existing_cols = [col for col in columns_only if col in available_cols]
            if existing_cols:
                df = df[existing_cols]
                print(f"Selected {len(existing_cols)} columns: {existing_cols[:5]}...")
            else:
                print("Warning: No requested columns were found. Using all columns.")

    except Exception as e:
        print(f"Error reading with skiprows: {e}")
        print("Trying alternative approach...")

        # Option 2: Alternative - read all data then filter out @ lines
        try:
            df_raw = pd.read_csv(
                file_path,
                sep="|",
                header=0,
                quoting=csv.QUOTE_NONE,
                encoding="utf-8",
                on_bad_lines=\"skip\",
                usecols=range(214),  # Only read first 214 columns to match header
            )
            # Filter out rows where first column starts with @
            df = df_raw[~df_raw.iloc[:, 0].astype(str).str.startswith("@")]
            print("Successfully loaded data using alternative method")

            # Handle columns selection for alternative method
            if columns_only:
                available_cols = list(df.columns)
                existing_cols = [col for col in columns_only if col in available_cols]
                if existing_cols:
                    df = df[existing_cols]

        except Exception as e2:
            print(f"Error with alternative approach: {e2}")
            return pd.DataFrame()  # Return empty DataFrame instead of None

    # Process rows if requested
    if process_rows and not df.empty:
        print(f"\nProcessing {len(df)} rows...")
        df.apply(lambda row: process_row_with_index_and_data(row, row.name), axis=1)

    # Show info if requested
    if show_info and not df.empty:
        print(f"\nLoaded dataframe with {len(df)} rows (skipped @ lines)")
        print(f"Columns: {list(df.columns[:5])}...")  # Show first 5 column names
        print("First few rows:")
        print(df.head())
    elif df.empty:
        print("Warning: DataFrame is empty")

    return df  # Always return the DataFrame


def compare_dataframes(
    df1, df2, key_columns=None, compare_columns=None, method="merge"
):
    """
    Compare two dataframes efficiently using different methods

    Args:
        df1, df2: DataFrames to compare
        key_columns: List of column names to use as keys for comparison
        compare_columns: List of column names to compare (None = all columns)
        method: 'merge', 'concat', 'set_ops', or 'element_wise'

    Returns:
        Dictionary with comparison results
    """
    if df1.empty or df2.empty:
        return {"error": "One or both DataFrames are empty"}

    # Default to first column as key if not specified
    if key_columns is None:
        key_columns = [df1.columns[0]]

    # Default to all columns if not specified
    if compare_columns is None:
        compare_columns = list(set(df1.columns).intersection(set(df2.columns)))

    results = {}

    # Ensure we have columns to compare
    if not compare_columns:
        return {"error": "No common columns found for comparison"}

    print(f"Comparing {len(compare_columns)} columns: {compare_columns[:5]}...")

    if method == "merge":
        # Most efficient for finding differences and similarities
        # Ensure no duplicate columns in selection
        all_columns_for_merge = key_columns.copy()
        for col in compare_columns:
            if col not in all_columns_for_merge:
                all_columns_for_merge.append(col)

        print(f"DEBUG: Merging on columns: {all_columns_for_merge}")
        print(f"DEBUG: Key columns: {key_columns}")

        # Verify all columns exist before merge
        missing_df1 = [col for col in all_columns_for_merge if col not in df1.columns]
        missing_df2 = [col for col in all_columns_for_merge if col not in df2.columns]

        if missing_df1:
            return {"error": f"Columns missing in DF1: {missing_df1}"}
        if missing_df2:
            return {"error": f"Columns missing in DF2: {missing_df2}"}

        # Inner join - records in both
        try:
            common = pd.merge(
                df1[all_columns_for_merge],
                df2[all_columns_for_merge],
                on=key_columns,
                how="inner",
                suffixes=("_df1", "_df2"),
            )
        except Exception as merge_error:
            return {"error": f"Merge failed: {str(merge_error)}"}

        # Left join - records only in df1
        only_df1 = pd.merge(
            df1[all_columns_for_merge],
            df2[key_columns],
            on=key_columns,
            how="left",
            indicator=True,
        )
        only_df1 = only_df1[only_df1["_merge"] == "left_only"].drop("_merge", axis=1)

        # Right join - records only in df2
        only_df2 = pd.merge(
            df1[key_columns],
            df2[all_columns_for_merge],
            on=key_columns,
            how="right",
            indicator=True,
        )
        only_df2 = only_df2[only_df2["_merge"] == "right_only"].drop("_merge", axis=1)

        results = {
            "common_records": len(common),
            "only_in_df1": len(only_df1),
            "only_in_df2": len(only_df2),
            "common_data": common,
            "df1_unique": only_df1,
            "df2_unique": only_df2,
        }

        # Find value mismatches within common records
        if len(common) > 0:
            value_mismatches = find_value_mismatches(common, compare_columns)
            results["value_mismatches"] = value_mismatches

    elif method == "set_ops":
        # Memory efficient for large datasets - uses set operations
        set1 = set(df1[key_columns[0]].astype(str))
        set2 = set(df2[key_columns[0]].astype(str))

        results = {
            "common_keys": set1.intersection(set2),
            "only_in_df1": set1.difference(set2),
            "only_in_df2": set2.difference(set1),
            "total_unique_keys": len(set1.union(set2)),
        }

    elif method == "element_wise":
        # For exact DataFrame comparison (same shape required)
        if df1.shape != df2.shape:
            results = {
                "error": "DataFrames must have same shape for element-wise comparison"
            }
        else:
            # Compare only specified columns
            df1_subset = df1[compare_columns]
            df2_subset = df2[compare_columns]

            differences = df1_subset != df2_subset
            results = {
                "identical_rows": (~differences.any(axis=1)).sum(),
                "different_rows": differences.any(axis=1).sum(),
                "differences_by_column": differences.sum().to_dict(),
                "difference_mask": differences,
            }

    return results


def find_value_mismatches(merged_df, compare_columns):
    """
    Find specific value mismatches in merged dataframe with _df1 and _df2 suffixes

    Args:
        merged_df: Result of merge operation with suffixes
        compare_columns: List of columns that were compared

    Returns:
        List of dictionaries containing mismatch details
    """
    mismatches = []

    for col in compare_columns:
        if col == merged_df.columns[0]:  # Skip key column
            continue

        col_df1 = f"{col}_df1"
        col_df2 = f"{col}_df2"

        if col_df1 in merged_df.columns and col_df2 in merged_df.columns:
            # Find rows where values differ
            different_mask = merged_df[col_df1] != merged_df[col_df2]

            # Handle NaN comparisons (NaN != NaN is True, but we want to treat NaN == NaN as True)
            nan_mask_df1 = merged_df[col_df1].isna()
            nan_mask_df2 = merged_df[col_df2].isna()
            both_nan = nan_mask_df1 & nan_mask_df2
            different_mask = different_mask & ~both_nan

            if different_mask.any():
                for idx in merged_df[different_mask].index:
                    row = merged_df.loc[idx]
                    key_value = row[merged_df.columns[0]]  # First column is the key

                    mismatches.append(
                        {
                            "key": key_value,
                            "column": col,
                            "df1_value": row[col_df1],
                            "df2_value": row[col_df2],
                            "row_index": idx,
                        }
                    )

    return mismatches


def print_detailed_mismatches(comparison_results, max_mismatches=50):
    """
    Print detailed information about mismatches between dataframes

    Args:
        comparison_results: Results dictionary from compare_dataframes
        max_mismatches: Maximum number of mismatches to display
    """
    print("\n" + "=" * 60)
    print("DETAILED MISMATCH REPORT")
    print("=" * 60)

    # Records only in DF1
    if comparison_results.get("only_in_df1", 0) > 0:
        print(f"\n🔴 RECORDS ONLY IN FILE 1: {comparison_results['only_in_df1']}")
        print("-" * 40)
        unique_df1 = comparison_results["df1_unique"]
        for idx, (_, row) in enumerate(unique_df1.iterrows()):
            if idx >= 10:  # Limit to first 10
                print(f"... and {len(unique_df1) - 10} more")
                break
            key_col = unique_df1.columns[0]
            print(f"  Key: {row[key_col]}")

    # Records only in DF2
    if comparison_results.get("only_in_df2", 0) > 0:
        print(f"\n🔴 RECORDS ONLY IN FILE 2: {comparison_results['only_in_df2']}")
        print("-" * 40)
        unique_df2 = comparison_results["df2_unique"]
        for idx, (_, row) in enumerate(unique_df2.iterrows()):
            if idx >= 10:  # Limit to first 10
                print(f"... and {len(unique_df2) - 10} more")
                break
            key_col = unique_df2.columns[0]
            print(f"  Key: {row[key_col]}")

    # Value mismatches within common records
    if "value_mismatches" in comparison_results:
        mismatches = comparison_results["value_mismatches"]
        if mismatches:
            print(f"\n🟡 VALUE MISMATCHES IN COMMON RECORDS: {len(mismatches)}")
            print("-" * 40)

            # Group mismatches by column for better readability
            mismatches_by_column = {}
            for mismatch in mismatches:
                col = mismatch["column"]
                if col not in mismatches_by_column:
                    mismatches_by_column[col] = []
                mismatches_by_column[col].append(mismatch)

            displayed_count = 0
            for column, column_mismatches in mismatches_by_column.items():
                if displayed_count >= max_mismatches:
                    remaining = len(mismatches) - displayed_count
                    print(
                        f"\n... and {remaining} more mismatches (use max_mismatches parameter to see more)"
                    )
                    break

                print(f"\n  📋 Column '{column}': {len(column_mismatches)} mismatches")

                for idx, mismatch in enumerate(
                    column_mismatches[:10]
                ):  # Show first 10 per column
                    key = mismatch["key"]
                    df1_val = mismatch["df1_value"]
                    df2_val = mismatch["df2_value"]

                    print(f"    Key: {key}")
                    print(f"      File 1: '{df1_val}'")
                    print(f"      File 2: '{df2_val}'")
                    print()

                    displayed_count += 1
                    if displayed_count >= max_mismatches:
                        break

                if len(column_mismatches) > 10:
                    print(
                        f"    ... and {len(column_mismatches) - 10} more mismatches in '{column}'"
                    )
        else:
            print("\n🟢 NO VALUE MISMATCHES FOUND IN COMMON RECORDS")

    # Summary
    total_issues = (
        comparison_results.get("only_in_df1", 0)
        + comparison_results.get("only_in_df2", 0)
        + len(comparison_results.get("value_mismatches", []))
    )

    print("\n" + "=" * 60)
    print(f"SUMMARY: {total_issues} total issues found")
    print(f"  • Records only in File 1: {comparison_results.get('only_in_df1', 0)}")
    print(f"  • Records only in File 2: {comparison_results.get('only_in_df2', 0)}")
    print(
        f"  • Value mismatches: {len(comparison_results.get('value_mismatches', []))}"
    )
    print(f"  • Matching records: {comparison_results.get('common_records', 0)}")
    print("=" * 60)


def load_and_compare_files(file1_path=None, file2_path=None, comparison_columns=None):
    """
    Load two FLD files and compare them efficiently

    Args:
        file1_path: Path to first file (None = prompt user)
        file2_path: Path to second file (None = prompt user)
        comparison_columns: List of column names to focus comparison on
    """
    # Get first file
    if file1_path is None:
        print("Select the first file:")
        file1_path = open_file_dialog()

    if not file1_path:
        print("No first file selected.")
        return None

    # Get second file
    if file2_path is None:
        print("Select the second file:")
        file2_path = open_file_dialog()

    if not file2_path:
        print("No second file selected.")
        return None

    print(f"Loading first file: {file1_path}")
    # Load only comparison columns if specified for memory efficiency
    df1 = read_file(
        file1_path, process_rows=False, show_info=False, columns_only=comparison_columns
    )

    print(f"Loading second file: {file2_path}")
    df2 = read_file(
        file2_path, process_rows=False, show_info=False, columns_only=comparison_columns
    )

    if df1.empty or df2.empty:
        print("Error: One or both files failed to load or are empty.")
        return None

    print(f"\nDataFrame 1 shape: {df1.shape}")
    print(f"DataFrame 2 shape: {df2.shape}")

    # Perform comparison
    if comparison_columns is None:
        # Use first few columns for comparison
        comparison_columns = list(df1.columns[:3])  # First 3 columns

    print(f"\nComparing on columns: {comparison_columns}")
    results = compare_dataframes(
        df1,
        df2,
        key_columns=[df1.columns[0]],
        compare_columns=comparison_columns,
        method="merge",
    )

    # Display basic results summary
    if "error" not in results:
        print(f"\n=== BASIC COMPARISON SUMMARY ===")
        print(f"Records in both files: {results['common_records']}")
        print(f"Records only in file 1: {results['only_in_df1']}")
        print(f"Records only in file 2: {results['only_in_df2']}")

        if "value_mismatches" in results:
            print(
                f"Value mismatches in common records: {len(results['value_mismatches'])}"
            )
    else:
        print(f"Error in comparison: {results['error']}")

    return {"df1": df1, "df2": df2, "comparison": results}


def main():
    """Main function to demonstrate usage"""
    print("=== FLD File Comparison Tool ===")
    print("1. Load single file")
    print("2. Compare two files")

    choice = input("Enter choice (1 or 2): ").strip()

    if choice == "1":
        # Single file mode
        file_path = open_file_dialog()
        if file_path:
            df = read_file(file_path)
            if not df.empty:
                print(f"\nDataFrame shape: {df.shape}")
                print(f"First column unique values: {df.iloc[:, 0].nunique()}")

    elif choice == "2":
        # Comparison mode - most memory efficient approach
        print("\nComparison Mode:")
        print("Select specific columns to compare (more memory efficient)")
        print("Common columns to compare: Code, Description, Symbol")

        # Example: focus on first 3 columns for comparison
        comparison_cols = [
            "#2010V# Code",
            "Description",
            "Layer",
            "Text Size",
            "Full Name",
            "Distinct Pt Layer",
            "Precision",
            "Attr ID",
            "Companion Codes",
            "Point Group",
            "Line Text Size",
            "Line Spacing",
            "PtDesc Layer",
            "Use MText",
            "MText Layer",
            "Symbol Name 2",
            "Symbol Layer 2",
            "Symbol Size 2",
            "Feature Type",
            "2nd Unit Symbol",
        ]

        # Option 1: Load full dataframes (if memory allows)
        results = load_and_compare_files(comparison_columns=comparison_cols)

        if results:
            print(
                "\\nComparison complete! Both DataFrames are available for further analysis."
            )

            # Example additional analysis
            df1, df2 = results["df1"], results["df2"]
            comp_results = results["comparison"]

            # Memory usage info
            df1_memory = df1.memory_usage(deep=True).sum() / 1024**2  # MB
            df2_memory = df2.memory_usage(deep=True).sum() / 1024**2  # MB
            print(f"Memory usage - DF1: {df1_memory:.2f} MB, DF2: {df2_memory:.2f} MB")

            # Print detailed mismatches
            print_detailed_mismatches(comp_results)

            # Ask if user wants to see more details
            show_more = (
                input("\\nWould you like to see more mismatches? (y/n): ")
                .lower()
                .strip()
            )
            if show_more in ["y", "yes"]:
                max_show = input(
                    "How many mismatches to display (default 100)? "
                ).strip()
                try:
                    max_show = int(max_show) if max_show else 100
                except:
                    max_show = 100
                print_detailed_mismatches(comp_results, max_mismatches=max_show)

    else:
        print("Invalid choice. Please run again and select 1 or 2.")


if __name__ == "__main__":
    main()
