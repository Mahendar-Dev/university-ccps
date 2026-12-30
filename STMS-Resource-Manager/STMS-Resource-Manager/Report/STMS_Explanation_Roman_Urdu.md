# STMS Resource Manager Simulator - Poora Project Roman Urdu Mein

Ye file poore project ki explanation hai, aasan Roman Urdu mein. Is mein problem, solution, har part ka matlab,
chalane ka tareeqa, natijay aur viva ki tayyari sab kuch hai. (English wali explanation `README.md` mein hai.)

---

## 1. Problem kya thi?

Humein ek **Smart Traffic Monitoring Station (STMS) Resource Manager Simulator** banana tha. Ye dikhata hai ke station ka
operating system memory, files aur disk requests kaise sambhalta hai, aur **kaun si techniques sab se behtar hain.**

Station kya hai? Chaurahe par ek chhota computer laga hai. Wo camera se gaariyan dekhta hai, number plate padhta hai, events save
karta hai, alert bhejta hai aur roz ki report banata hai. Is computer ki **memory kam** hai aur **ek hi hard disk** hai. Is liye
operating system ko 4 faislay samajhdari se karne parte hain:

1. Kaun sa program memory mein kahan baithe?
2. Memory bhar jaye to kaun sa purana page nikal kar naya laayein?
3. Files disk ke blocks mein kaise rakhein?
4. Disk ki bohat si requests ho to kis order mein serve karein (aur urgent alert kab)?

Har faisle ke kai tareeqe (algorithms) hote hain. Humne un sab ko apne data par chala kar compare kiya.

## 2. Solution kya hai?

Humne asli operating system nahi banaya. Humne **simulator** (nakli program) banaya hai. Wo har faisle ke algorithms ko chalata hai,
numbers nikalta hai (kitne process wait kar rahe hain, kitne page faults huye, kitni file operations fail huin, head kitna chala)
aur batata hai ke humare data ke liye kaun sa tareeqa sab se behtar nikla.

Simulator **Python** mein hai (koi extra library install nahi karni). Do tareeqon se chalta hai:
- **Command line:** `python main.py`
- **Web app (localhost):** `python app.py`, jis mein animations bhi hain.

## 3. Folder aur chalane ka tareeqa

`Backend/` mein Python code, `Frontend/` mein web app, `Report/` mein report aur `Screenshots/` mein tasveerein hain.

```
cd Backend
python app.py            # web app: http://localhost:8000
python main.py --all     # command-line
```
Linux par `python` ki jagah `python3`.

---

## 5. Har part ko aasan misaal ke saath samjhein

### Part 1: Memory allocation (parking ki tarah)
Memory mein khali jagahein (holes) alag alag size ki hain, aur programs (processes) aate hain. Har program ko **ek hi tukre**
mein jagah chahiye.
- **First-Fit:** pehli jagah jo kaafi ho.
- **Best-Fit:** sab se chhoti jagah jo abhi bhi kaafi ho.
- **Worst-Fit:** sab se badi jagah.

Hum dekhte hain: kitne programs aaye, kitne **wait** par reh gaye, aur kitni jagah tukron mein bikhar kar bekaar hui
(**external fragmentation**: kul khali memory kaafi hai, lekin tukron mein bati hui hai).

**Humare data ka natija:** 16 holes aur 17 processes. `FrameBuffer` (425 KB) sab se bare hole (390 KB) se bhi bara hai, is liye wo
kisi algorithm mein fit nahi hota (task ki shart). **Best-Fit sab se behtar** raha: 16 processes place huye, sirf 1 wait.
First-Fit mein 2 aur Worst-Fit mein 4 processes wait par reh gaye. Worst-Fit isi liye kharab hai ke wo bare holes ko tod deta hai.

### Part 2: Paging (mez par kitabon ki tarah)
Maan lein mez par sirf 3 kitabein aati hain (frames), aur kaam 14 kitabon (pages) se karna hai. Nayi kitab chahiye aur mez bhari hai
to kaun si purani wapas rakhein?
- **FIFO:** jo sab se pehle aayi.
- **LRU:** jo sab se der se use hui.
- **Optimal:** jo aage sab se der baad use hogi (future pata hona chahiye, isi liye real nahi, sirf lower limit).

Jab page memory mein na mile to **page fault** hota hai. **Hit ratio = hits / total references.**
Page size 4 KB, aur shuru mein saare frames khali (pure demand paging).

**Humare data ka natija:** 86 references, 14 alag pages (process `FrameGrabber`).

| Algorithm | 3 frames | 4 frames | 5 frames |
|---|---|---|---|
| FIFO | 51 faults | 46 | 40 |
| LRU | 49 | 45 | 39 |
| Optimal | 41 | 33 | 28 |

Optimal sab se kam, LRU FIFO se thora behtar. Sawal tha: **kya zyada frames hamesha kam faults dete hain?** Nahi. FIFO mein
kabhi kabhi zyada frames se faults **barh** jate hain (**Belady's anomaly**). Classic string `1 2 3 4 1 2 5 1 2 3 4 5` par FIFO 3 frames mein
9 aur 4 frames mein 10 faults deta hai. LRU aur Optimal mein ye kabhi nahi hota. Humari apni string mein ye nahi hua, lekin demo dikhaya hai.

### Part 3: File management (almari ke khanon ki tarah)
Disk ke 48 blocks hain. Do cheezein sath rakhte hain: **directory table** (file ka naam aur uske blocks) aur **bit vector**
(har block ka ek bit: 0 = free, 1 = used).
- **Contiguous:** file ke saare blocks ek saath. Fast, lekin file barh nahi sakti agar agla block bhara ho, aur jagah bikhar jati hai.
- **Indexed:** blocks kahin bhi ho sakte hain, aur ek **index block** batata hai ke kahan kahan hain. Jagah ka masla nahi, lekin har file ke liye ek extra block
  aur read mein ek extra access lagta hai.

Same 18 operations (create, read, append, delete) dono par chalaye.

**Humare data ka natija:**
- **Contiguous mein 2 operations fail huye:** operation 7 (`clip_101` ko barhana: agla block bhara tha) aur operation 17 (`clip_108`, 12 blocks:
  13 blocks khali the lekin sab se bara tukra sirf 7 ka tha, yani external fragmentation).
- **Indexed mein 1 fail hua:** operation 17 (12 data + 1 index = 13 blocks chahiye the, sirf 8 free the, yani disk full).

### Part 4: Disk scheduling (lift ki tarah)
Disk ka head cylinders par chalta hai. Bohat si requests hain (32), jin mein ek **urgent alert** hai (cylinder 323). OS ko order tay karna hai
taake head kam chale aur alert jaldi serve ho. Humare data mein 1000 cylinders, head 439 par, direction neeche (down).
- **FCFS:** jo pehle aaya wo pehle.
- **SSTF:** jo sab se qareeb ho (door wali request ko bohat der mauqa nahi milta, **starvation**).
- **SCAN:** ek taraf aakhir tak jao, phir palto (lift ki tarah).
- **C-SCAN:** ek taraf chalo, wapas shuru par jump karo.
- **LOOK / C-LOOK:** SCAN / C-SCAN jaise, lekin sirf aakhri request tak jate hain, disk ke aakhir tak nahi.

**Humare data ka natija:**

| Algorithm | Kul head movement | Alert kab serve hui |
|---|---|---|
| FCFS | 10,305 | 17th |
| SSTF | 1,553 | 24th |
| SCAN | 1,416 | 3rd |
| C-SCAN | 1,969 | 3rd |
| LOOK | **1,392** | 3rd |
| C-LOOK | 1,901 | 3rd |

**LOOK recommend hua** (sab se kam movement aur alert jaldi). SSTF ki movement kam hai lekin alert 24th par serve hui. Ek zaroori baat:
alert head ki direction mein tha, is liye jaldi serve hui. Asal system mein alert ko hamesha pehle serve karne ka alag rule hona chahiye.

### Part 5: Monitoring aur logging
**Monitoring** matlab system ki halat par nazar rakhna (kitni memory zaya hui, kitne page faults, kitni files fail huin, kitne blocks free,
head kitna chala). **Logging** matlab ye sab kuch ek file mein likhte jana taake baad mein dekh sakein ke kya hua. Humare project mein ye
Summary tab aur `Backend/logs/stms_run.log` file hai. Iska koi alag algorithm nahi hota.

## 6. Web app ke tabs

| Tab | Kya dikhata hai |
|---|---|
| Memory | "Watch it allocate": processes holes mein girte hain (animation), comparison table |
| Paging | Faults ka chart, hit ratio, step-by-step animated trace |
| Files | Slider ya Play se disk blocks ka bharna aur fail honay wale operations |
| Disk | Road par head ki animation, alert ka red dot, sab algorithms ke paths |
| Summary | Monitoring cards aur event log (download bhi kar sakte hain) |
| Input data | Apna data badal kar dobara run karein. Task ki shartein tootein to warning aati hai |

Upar right par **Night / Day** switch hai. Report ke screenshots ke liye Day behtar rahega.

## 7. Apna data kaise badlein?

Har group ka data alag hona chahiye. Web app ke **Input data** tab se badal kar **Run simulation** dabayein, ya in files ke upar wale
constants edit karein:
- `memory_alloc.py`: `HOLES`, `PROCESSES` (kam az kam 15, 15)
- `paging.py`: `REF_STRING` (kam az kam 50 references)
- `file_mgmt.py`: `DISK_BLOCKS` (32 se 64), `OPS` (kam az kam 10 operations)
- `disk_sched.py`: `CYLINDERS` (200 se 1000), `HEAD_START`, `DIRECTION`, `REQUESTS` (kam az kam 30), `ALERT_CYL`

## 8. Report

`STMS_Project_Report.docx` mein: Introduction, Literature Review, Designed Model (system design diagram ke saath), Methodology (apna poora data),
Result and Discussion, References, aur Appendix (run guide, poora source code, output log). Cover page par apne naam aur teacher ka naam khud likhna hai.
Word kholne ke baad References check kar lein, aur Table of Contents (agar update ka sawal aaye) to **Yes** dabayein.

## 9. Viva ke liye yaad rakhne wali baatein

1. **Problem ek jumle mein:** "Humein Smart Traffic Monitoring Station ka Resource Manager Simulator banana tha jo dikhaye ke station ka OS
   memory, files aur disk kaise sambhalta hai, aur kaun si techniques sab se behtar hain."
2. **Techniques kis hisse ki hain:** Memory: First/Best/Worst-Fit. Paging: FIFO/LRU/Optimal. Files: Contiguous/Indexed.
   Disk: FCFS/SSTF/SCAN/C-SCAN/LOOK/C-LOOK. (Monitoring/logging ka koi algorithm nahi.)
3. **Koi ek algorithm har jagah best nahi hota.** Har ek mein speed, jagah ka zaya hona, fairness aur extra kharch ka trade-off hota hai.
4. Apne numbers hamesha screen se padhein, aur data ki wajah (jaise FrameBuffer ka hole se bara hona) samjha sakein.
5. Teacher koi number badalne ko kahe to Input data tab mein badal kar Run karna practice kar lein.

## 10. Agar masla aaye

- `ModuleNotFoundError: No module named 'memory_alloc'`: koi file missing hai ya aap galat folder mein hain. `Backend` folder mein `ls` chalayein aur check karein ke saari `.py` files `app.py` ke saath hain.
- `can't open file ... app.py`: zip extract karne par pehle `cd Backend` karein.
- Page khali ya "Could not reach the server": terminal band ho gaya, dobara `python app.py` chalayein.
- Purana page nazar aaye to browser mein **Ctrl+F5** dabayein.
