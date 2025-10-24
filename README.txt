
AI-Driven Smart Timetable Management System (Professional Edition)
Folder: /mnt/data/AI_Scheduler

How to run:
1. Ensure Python 3.8+ is installed.
2. Install dependency: python-constraint
   pip install python-constraint
   (Optional for PDF export) pip install reportlab
3. Open a terminal and run:
   python scheduler.py
4. GUI will start. Use 'Prepare environment' to create templates if missing.
5. Edit CSV files in config/ to reflect your real data, then 'Generate Timetable'.

Files created:
- scheduler.py         (main application)
- utils/rules.py       (optional overrides for suggestions)
- config/*.csv         (templates and data)
- outputs/             (exports will be saved here)

