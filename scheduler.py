import csv
import threading
from constraint import Problem
import tkinter as tk
from tkinter import messagebox, ttk

def load_csv(filename):
    """Load a CSV file into a list of rows."""
    try:
        with open(filename, newline='') as f:
            return list(csv.reader(f))
    except FileNotFoundError:
        messagebox.showerror("Error", f"Missing file: {filename}")
        return []


def load_groups():
    groups = load_csv("groups.csv")
    group_subjects = {}
    for row in groups[1:]:
        if len(row) < 3:
            continue
        group, subject, sessions = row[0], row[1], int(row[2])
        group_subjects.setdefault(group, []).append((subject, sessions))
    return group_subjects


def load_teachers():
    teachers = load_csv("teachers.csv")
    teacher_subject = {}
    teacher_availability = {}
    for row in teachers[1:]:
        if len(row) < 3:
            continue
        teacher, subject, slots = row[0], row[1], row[2].split(';')
        teacher_subject[subject] = teacher
        teacher_availability[teacher] = slots
    return teacher_subject, teacher_availability


def load_rooms():
    rooms = load_csv("rooms.csv")
    room_type = {}
    for row in rooms[1:]:
        if len(row) < 2:
            continue
        room_type[row[0]] = row[1]
    return room_type


def load_subject_roomtypes():
    subjects = load_csv("subjects.csv")
    subject_roomtype = {}
    for row in subjects[1:]:
        if len(row) < 2:
            continue
        subject_roomtype[row[0]] = row[1]
    return subject_roomtype


def load_timeslots():
    times = load_csv("timeslots.csv")
    return [row[0] for row in times[1:]]

def build_problem():
    group_subjects = load_groups()
    teacher_subject, teacher_availability = load_teachers()
    room_type = load_rooms()
    subject_roomtype = load_subject_roomtypes()
    timeslots = load_timeslots()

    problem = Problem()
    variables = []

    for group in group_subjects:
        for (subject, sessions) in group_subjects[group]:
            teacher = teacher_subject.get(subject)
            if not teacher:
                print(f"⚠️ No teacher assigned for {subject}")
                continue
            needed_roomtype = subject_roomtype.get(subject)
            allowed_rooms = [r for r in room_type if room_type[r] == needed_roomtype]
            allowed_slots = teacher_availability.get(teacher, [])

            domain = [(room, slot) for room in allowed_rooms for slot in allowed_slots]

            if not domain:
                print(f"⚠️ Empty domain for {group}-{subject}. Check CSV data.")
                continue

            for session_num in range(1, sessions + 1):
                var = f"{group}_{subject}_{session_num}"
                variables.append(var)
                problem.addVariable(var, domain)

    
    def room_no_double_booking(*assignments):
        seen = set()
        for val in assignments:
            if val in seen:
                return False
            seen.add(val)
        return True
    problem.addConstraint(room_no_double_booking, variables)

   
    teacher_vars = {}
    for var in variables:
        group, subject, _ = var.split('_')
        teacher = teacher_subject.get(subject)
        if teacher:
            teacher_vars.setdefault(teacher, []).append(var)

    for teacher, vars_list in teacher_vars.items():
        def teacher_time_constraint(*assignments):
            times = [slot for (_, slot) in assignments]
            return len(times) == len(set(times))
        problem.addConstraint(teacher_time_constraint, vars_list)

    group_vars = {}
    for var in variables:
        group = var.split('_')[0]
        group_vars.setdefault(group, []).append(var)

    for group, vars_list in group_vars.items():
        def group_time_constraint(*assignments):
            times = [slot for (_, slot) in assignments]
            return len(times) == len(set(times))
        problem.addConstraint(group_time_constraint, vars_list)

    return problem, variables


def solve_with_timeout(problem, seconds=10):
    """Runs CSP solver with a timeout to prevent GUI freeze."""
    result = [None]
    def worker():
        result[0] = next(problem.getSolutionIter(), None)
    t = threading.Thread(target=worker)
    t.start()
    t.join(timeout=seconds)
    if t.is_alive():
        print("⏳ Timeout reached: CSP took too long.")
        return None
    return result[0]


class SchedulerGUI:
    def __init__(self, root):
        self.root = root
        root.title("AI-Based Timetable Scheduler")
        root.geometry("900x600")
        root.configure(bg="#eaf3fb")

        tk.Label(root, text="AI-Based Timetable Scheduler", font=("Helvetica", 20, "bold"), bg="#007acc", fg="white", pady=10).pack(fill='x')

        self.frame = tk.Frame(root, bg="#eaf3fb")
        self.frame.pack(pady=20)

        self.generate_btn = tk.Button(self.frame, text="Generate Timetable", command=self.generate_timetable,
                                      bg='#007acc', fg='white', font=('Arial', 14, 'bold'), width=20)
        self.generate_btn.grid(row=0, column=0, padx=20)

        self.export_btn = tk.Button(self.frame, text="Export Timetable to CSV", command=self.export_timetable,
                                    bg='green', fg='white', font=('Arial', 14, 'bold'), width=20)
        self.export_btn.grid(row=0, column=1, padx=20)
        self.export_btn.config(state='disabled')

        # Table View
        self.tree = ttk.Treeview(root, columns=("Group", "Subject", "Session", "Room", "Time"), show='headings')
        for col in self.tree["columns"]:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150, anchor="center")
        self.tree.pack(padx=20, pady=10, fill='both', expand=True)

        # Add scrollbar
        scroll_y = ttk.Scrollbar(root, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scroll_y.set)
        scroll_y.pack(side='right', fill='y')

        self.solution = None

    def generate_timetable(self):
        self.tree.delete(*self.tree.get_children())
        self.export_btn.config(state='disabled')

        print("🧠 Building CSP...")
        self.problem, self.variables = build_problem()
        print(f"📊 Variables loaded: {len(self.variables)}")

        if not self.variables:
            messagebox.showerror("Error", "No valid data found in CSV files.")
            return

        self.solution = solve_with_timeout(self.problem, seconds=8)

        if not self.solution:
            messagebox.showerror("No Solution", "No valid timetable could be generated.\nCheck CSV data or constraints.")
            return

        for var, (room, time) in self.solution.items():
            group, subject, session = var.split('_')
            self.tree.insert("", "end", values=(group, subject, session, room, time))

        self.export_btn.config(state='normal')
        messagebox.showinfo("Success", "Timetable generated successfully!")

    def export_timetable(self):
        if not self.solution:
            messagebox.showerror("Error", "No timetable to export. Generate first.")
            return

        with open("generated_timetable.csv", "w", newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["Group", "Subject", "Session", "Room", "Time"])
            for var, (room, time) in self.solution.items():
                group, subject, session = var.split('_')
                writer.writerow([group, subject, session, room, time])

        messagebox.showinfo("Export Complete", "Timetable saved as 'generated_timetable.csv'.")


if __name__ == "__main__":
    root = tk.Tk()
    gui = SchedulerGUI(root)
    root.mainloop()
