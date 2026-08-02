Place one class transcript PDF per file in this folder, then run:

  run.bat

Or:

  py -3 main.py

Each PDF is analysed separately. Output files are named:

  <pdf_filename>_Academic_performance_analysis.xlsx
  <pdf_filename>_Academic_performance_analysis.pdf

Examples:
  input\1H3.pdf  ->  output\1H3_Academic_performance_analysis.xlsx
  input\1G1.pdf  ->  output\1G1_Academic_performance_analysis.xlsx

To merge all PDFs into one combined report:

  combine.bat
  combine.bat Year1_All_Classes

Or:

  py -3 main.py --merge -n Combined_Cohort

Only Semester 1 results are analysed; Semester 2 is ignored.
