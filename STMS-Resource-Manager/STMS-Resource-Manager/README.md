# 🚦 STMS Resource Manager Simulator

[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white)

<p align="center">
  <img src="./Screenshots/STMS_Architecture_Overview.png" alt="STMS architecture diagram" width="900">
</p>

An **Operating Systems Complex Computing Problem (CCP)**: a simulator showing how the operating system of a Smart Traffic Monitoring Station manages its limited memory and single hard disk.

Written in **Python 3** using only the standard library, with a command-line menu and an animated local web app.

## 📄 Documentation

- [Project Report (PDF)](./Report/STMS_Project_Report.pdf) · [Word](./Report/STMS_Project_Report.docx)
- [Roman Urdu Explanation](./Report/STMS_Explanation_Roman_Urdu.md)

---

## 🌍 The Real-World Problem

A traffic station runs camera capture, number-plate reading, alerts and reports on one small computer. These tasks compete for memory and disk, so the choice of technique decides whether a process can start and how soon an urgent alert is served. This simulator compares the choices with numbers.

---

## ✨ Features

| Part | Algorithms |
|---|---|
| Memory allocation | First-Fit, Best-Fit, Worst-Fit, external fragmentation |
| Page replacement | FIFO, LRU, Optimal (3, 4, 5 frames), Belady's anomaly demo |
| File allocation | Contiguous and Indexed, directory table, bit vector |
| Disk scheduling | FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK with an urgent alert |
| Monitoring | Summary and log file |

## ▶️ How to Run

Requires Python 3.8 or newer. No packages to install.

```bash
git clone https://github.com/Mahendar-Dev/university-ccps.git
cd university-ccps/STMS-Resource-Manager/Backend
python3 app.py            # web app at http://localhost:8000
python3 main.py           # command-line menu
python3 main.py --all     # all parts and summary
```

On Windows use `python` instead of `python3`. If the menu does not appear in Git Bash, run `winpty python main.py`.
Stop the web app with `Ctrl+C`. If port 8000 is busy, run `python3 app.py 8080`.

## 📊 Results (sample data)

| Part | Result |
|---|---|
| Memory | Best-Fit placed 16 of 17 processes. First-Fit left 2 waiting, Worst-Fit 4 |
| Paging (3 frames) | Page faults: FIFO 51, LRU 49, Optimal 41 |
| Files | Contiguous failed 2 operations, Indexed failed 1 |
| Disk | LOOK: 1,392 cylinders, alert served 3rd (FCFS: 10,305) |

## 📁 Repository Structure

```
📦 STMS-Resource-Manager
 ┣ 📂 Backend       # Python: algorithms, server, command line
 ┣ 📂 Frontend      # HTML, CSS, JavaScript web app
 ┣ 📂 Report        # project report, Roman Urdu explanation
 ┣ 📂 Screenshots   # app screenshots, diagram
 ┗ 📜 README.md
```

---

## 📸 Screenshots

<p align="center">
  <img src="./Screenshots/memory.png" alt="Memory tab" width="420">
  <img src="./Screenshots/paging.png" alt="Paging tab" width="420">
  <img src="./Screenshots/files.png" alt="Files tab" width="420">
  <img src="./Screenshots/disk.png" alt="Disk tab" width="420">
  <img src="./Screenshots/summary.png" alt="Summary tab" width="420">
</p>

Full explanation in Roman Urdu: [Report/STMS_Explanation_Roman_Urdu.md](./Report/STMS_Explanation_Roman_Urdu.md)

---

## 👨‍💻 Author

**Mahendar Dev**, Cyber Security student · [GitHub](https://github.com/Mahendar-Dev)
