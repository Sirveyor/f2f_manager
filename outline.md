# Field to Finish Manager
## Import Data
[x] - Read a field-to-finish definition file into a pandas dataframe.
[x] - Force pandas to ignore the quote character.
[x] - Read one of the other field-to-finish files to compare
[x] - Force pandas to ignore the quote character.

## Compare the two files.
[x] - Compare field values for each code
[x] - Fields to check: [
    Description, Layer, Text Size, Full Name, Distinct Pt layer, Precision, 
    Attr ID, Companion Codes, Point Group, Line Text Size, Line Spacing, PtDesc Layer, Use MText, MText Layer, Symbol Name 2, Symbol Layer 2, Symbol Size 2, Feature Type, 2nd Unit Symbol
    ]

## Report diffences
[x] - Include source file name
[x] - Compared file name
[x] - Compared code and fields that do not match and source field value.

## Standardize the Files
- Make backups of the source files
- Create a new file to save as a standard
- Prompt the user when a mismatch is found to supply the correct value
- Replace the incorect value with the correct value.
- Save the files.
