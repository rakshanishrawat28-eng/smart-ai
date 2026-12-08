"""
Smart AI Learning Quiz - Class 11 (Physics, Chemistry, Maths)

A zero-dependency Python web app (standard library only).
Run:  python app.py      then open http://127.0.0.1:8000

Features
- 3 subjects x 3 chapters x 5 questions (45 questions)
- Server-side grading (answers are never sent to the browser before submit)
- Score, level, per-topic analysis, personalised improvement plan
- Progress tracking: compares with your previous attempt on the same chapter
"""

import json
import os
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))
# Vercel's filesystem is read-only except /tmp (which is temporary).
if os.environ.get("VERCEL"):
    DATA_DIR = "/tmp/data"
else:
    DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
RESULTS_FILE = os.path.join(DATA_DIR, "results.json")
_lock = threading.Lock()


def Q(question, options, answer, topic, explanation):
    """Build a question. `answer` is the index (0-3) of the correct option."""
    return {"q": question, "o": options, "a": answer, "t": topic, "e": explanation}


# --------------------------------------------------------------------------
# Question bank: subject -> chapter -> 5 questions
# --------------------------------------------------------------------------
BANK = {
    "Physics": {
        "Units and Measurements": [
            Q("What is the dimensional formula of force?",
              ["[M L T^-2]", "[M L^2 T^-2]", "[M L T^-1]", "[M L^2 T^-3]"], 0,
              "Dimensions", "Force = mass x acceleration = M x L T^-2 = [M L T^-2]."),
            Q("Which is the SI unit of luminous intensity?",
              ["Lumen", "Candela", "Lux", "Watt"], 1,
              "SI units", "The candela (cd) is the SI base unit of luminous intensity."),
            Q("How many significant figures are there in 0.00450?",
              ["2", "3", "4", "5"], 1,
              "Significant figures",
              "Leading zeros are not significant; 4, 5 and the trailing 0 are. So 3."),
            Q("Which pair of quantities has the same dimensions?",
              ["Work and power", "Work and torque", "Force and pressure", "Momentum and energy"], 1,
              "Dimensions", "Work and torque both have dimensions [M L^2 T^-2]."),
            Q("x = 2.0 +/- 0.1 and y = 3.0 +/- 0.1. What is the absolute error in x + y?",
              ["0.1", "0.2", "0.05", "0.3"], 1,
              "Errors", "For a sum, absolute errors add: 0.1 + 0.1 = 0.2."),
        ],
        "Motion in a Straight Line": [
            Q("A car moving at 20 m/s brakes with deceleration 5 m/s^2. Stopping distance?",
              ["20 m", "30 m", "40 m", "50 m"], 2,
              "Kinematics", "v^2 = u^2 - 2as gives 0 = 400 - 10s, so s = 40 m."),
            Q("The slope of a position-time graph gives:",
              ["Acceleration", "Velocity", "Displacement", "Jerk"], 1,
              "Graphs", "Slope of x-t graph = dx/dt = velocity."),
            Q("A ball is thrown up at 20 m/s (g = 10 m/s^2). Maximum height?",
              ["10 m", "20 m", "30 m", "40 m"], 1,
              "Free fall", "H = u^2 / 2g = 400 / 20 = 20 m."),
            Q("The area under a velocity-time graph gives:",
              ["Acceleration", "Speed", "Displacement", "Force"], 2,
              "Graphs", "Integral of v dt is displacement."),
            Q("A body starts from rest with a = 2 m/s^2. Distance covered in 5 s?",
              ["10 m", "20 m", "25 m", "50 m"], 2,
              "Kinematics", "s = (1/2) a t^2 = 0.5 x 2 x 25 = 25 m."),
        ],
        "Laws of Motion": [
            Q("Newton's first law of motion is also called the law of:",
              ["Inertia", "Momentum", "Action-reaction", "Gravitation"], 0,
              "Newton's laws", "A body keeps its state of rest or uniform motion unless acted on by a force: inertia."),
            Q("A force of 10 N acts on a 2 kg body. Its acceleration is:",
              ["2 m/s^2", "5 m/s^2", "10 m/s^2", "20 m/s^2"], 1,
              "Newton's laws", "a = F / m = 10 / 2 = 5 m/s^2."),
            Q("The SI unit of linear momentum is:",
              ["kg m/s^2", "kg m/s", "N s^2", "kg m^2/s"], 1,
              "Momentum", "Momentum = mass x velocity = kg m/s (same as N s)."),
            Q("Rocket propulsion is based on conservation of:",
              ["Energy", "Angular momentum", "Linear momentum", "Mass"], 2,
              "Momentum", "Exhaust gases go backward, rocket gains equal forward momentum."),
            Q("A 5 kg block rests on a surface with mu = 0.2 (g = 10 m/s^2). Maximum friction force?",
              ["1 N", "5 N", "10 N", "50 N"], 2,
              "Friction", "f = mu m g = 0.2 x 5 x 10 = 10 N."),
        ],
    },
    "Chemistry": {
        "Some Basic Concepts of Chemistry": [
            Q("What is the molar mass of water (H2O)?",
              ["16 g/mol", "18 g/mol", "20 g/mol", "2 g/mol"], 1,
              "Mole concept", "2 x 1 + 16 = 18 g/mol."),
            Q("Number of particles in one mole of a substance:",
              ["6.022 x 10^21", "6.022 x 10^22", "6.022 x 10^23", "6.022 x 10^24"], 2,
              "Mole concept", "Avogadro's number is 6.022 x 10^23."),
            Q("Who gave the law of conservation of mass?",
              ["Dalton", "Lavoisier", "Proust", "Avogadro"], 1,
              "Laws of chemical combination", "Lavoisier showed mass is neither created nor destroyed in a reaction."),
            Q("A compound has C 40%, H 6.7%, O 53.3%. Its empirical formula is:",
              ["CHO", "CH2O", "C2H4O", "CH4O"], 1,
              "Empirical formula", "Moles: C 3.33, H 6.7, O 3.33; ratio 1 : 2 : 1 gives CH2O."),
            Q("Molarity of a solution of 4 g NaOH (M = 40) in 500 mL?",
              ["0.1 M", "0.2 M", "0.4 M", "0.8 M"], 1,
              "Concentration", "Moles = 4/40 = 0.1; volume 0.5 L; M = 0.1/0.5 = 0.2 M."),
        ],
        "Structure of Atom": [
            Q("Who discovered the electron?",
              ["Rutherford", "Bohr", "J. J. Thomson", "Chadwick"], 2,
              "Atomic models", "J. J. Thomson discovered the electron using cathode ray tubes."),
            Q("Maximum number of electrons in the n = 3 shell:",
              ["8", "18", "32", "2"], 1,
              "Quantum numbers", "Maximum electrons = 2n^2 = 2 x 9 = 18."),
            Q("Number of neutrons in sodium-23 (atomic number 11)?",
              ["11", "12", "23", "34"], 1,
              "Atomic number and mass", "Neutrons = mass number - atomic number = 23 - 11 = 12."),
            Q("An electron with azimuthal quantum number l = 1 is in which subshell?",
              ["s", "p", "d", "f"], 1,
              "Quantum numbers", "l = 0 is s, l = 1 is p, l = 2 is d, l = 3 is f."),
            Q("According to the Aufbau principle, which orbital fills right after 4s?",
              ["4p", "3d", "4d", "3p"], 1,
              "Electronic configuration", "Order: ... 3p, 4s, 3d, 4p ..., so 3d follows 4s."),
        ],
        "Classification of Elements and Periodicity": [
            Q("The modern periodic law states that properties of elements are periodic functions of their:",
              ["Atomic mass", "Atomic number", "Number of neutrons", "Atomic volume"], 1,
              "Periodic law", "Moseley's modern periodic law uses atomic number."),
            Q("Which element is the most electronegative?",
              ["Oxygen", "Chlorine", "Fluorine", "Nitrogen"], 2,
              "Periodic trends", "Fluorine has the highest electronegativity (4.0 on Pauling scale)."),
            Q("Across a period from left to right, atomic radius generally:",
              ["Increases", "Decreases", "Stays constant", "First increases then decreases"], 1,
              "Periodic trends", "Nuclear charge increases while shells stay the same, pulling electrons closer."),
            Q("Noble gases belong to which group?",
              ["Group 1", "Group 17", "Group 18", "Group 16"], 2,
              "Groups and blocks", "Noble gases are in Group 18 with filled outer shells."),
            Q("Which has the highest first ionisation enthalpy: Na, Mg, Al or Ne?",
              ["Na", "Mg", "Al", "Ne"], 3,
              "Periodic trends", "Noble gases have stable configurations, so Ne is hardest to ionise."),
        ],
    },
    "Maths": {
        "Sets": [
            Q("How many subsets does the set {1, 2, 3} have?",
              ["3", "6", "8", "9"], 2,
              "Subsets", "A set with n elements has 2^n subsets: 2^3 = 8."),
            Q("If n(A) = 10, n(B) = 8 and n(A n B) = 3, then n(A u B) =",
              ["18", "15", "21", "11"], 1,
              "Union and intersection", "n(A u B) = 10 + 8 - 3 = 15."),
            Q("If A = {1, 2, 3, 4} and B = {3, 4, 5}, then A - B =",
              ["{1, 2}", "{5}", "{3, 4}", "{1, 2, 5}"], 0,
              "Set operations", "A - B contains elements of A not in B: {1, 2}."),
            Q("By De Morgan's law, (A u B)' equals:",
              ["A' u B'", "A' n B'", "A n B", "A u B"], 1,
              "De Morgan's laws", "The complement of a union is the intersection of complements."),
            Q("Which of these is the empty set?",
              ["{x : x^2 = 4}", "{x : x^2 + 1 = 0, x real}", "{0}", "{x : x > 0}"], 1,
              "Types of sets", "x^2 + 1 = 0 has no real solution, so the set is empty."),
        ],
        "Trigonometric Functions": [
            Q("sin^2(theta) + cos^2(theta) =",
              ["0", "1", "2", "tan^2(theta)"], 1,
              "Identities", "This is the fundamental Pythagorean identity."),
            Q("60 degrees in radians is:",
              ["pi/6", "pi/4", "pi/3", "pi/2"], 2,
              "Radian measure", "60 x pi/180 = pi/3."),
            Q("The value of sin 30 degrees is:",
              ["1/2", "sqrt(3)/2", "1", "1/sqrt(2)"], 0,
              "Standard values", "sin 30 degrees = 1/2."),
            Q("cos 2x can be written as:",
              ["2 sin x cos x", "1 - 2 sin^2 x", "1 + 2 sin^2 x", "sin^2 x - cos^2 x"], 1,
              "Compound angle formulas", "cos 2x = cos^2 x - sin^2 x = 1 - 2 sin^2 x."),
            Q("The principal period of sin x is:",
              ["pi", "2 pi", "pi/2", "4 pi"], 1,
              "Graphs and periodicity", "sin(x + 2 pi) = sin x, and 2 pi is the smallest such positive value."),
        ],
        "Permutations and Combinations": [
            Q("The value of 5! is:",
              ["24", "60", "120", "720"], 2,
              "Factorials", "5! = 5 x 4 x 3 x 2 x 1 = 120."),
            Q("The value of 5P2 is:",
              ["10", "20", "25", "60"], 1,
              "Permutations", "nPr = n!/(n-r)! = 5!/3! = 20."),
            Q("The value of 6C2 is:",
              ["12", "15", "30", "36"], 1,
              "Combinations", "6C2 = (6 x 5) / 2 = 15."),
            Q("How many different arrangements of the letters of the word MATH are possible?",
              ["12", "16", "24", "64"], 2,
              "Arrangements", "4 distinct letters: 4! = 24."),
            Q("If nC2 = nC6, then n =",
              ["6", "8", "10", "12"], 1,
              "Properties of nCr", "nCr = nC(n-r), so 2 + 6 = n, giving n = 8."),
        ],
    },
}


# --------------------------------------------------------------------------
# Storage
# --------------------------------------------------------------------------
def load_results():
    try:
        with open(RESULTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_results(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = RESULTS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, RESULTS_FILE)


# --------------------------------------------------------------------------
# Grading + "smart" analysis
# --------------------------------------------------------------------------
def level_for(pct):
    if pct >= 80:
        return "Excellent"
    if pct >= 60:
        return "Good"
    if pct >= 40:
        return "Needs practice"
    return "Needs revision"


def grade(name, subject, chapter, answers):
    questions = BANK[subject][chapter]
    review, topics = [], {}
    score = 0

    for i, q in enumerate(questions):
        chosen = answers.get(str(i))
        chosen = chosen if isinstance(chosen, int) and 0 <= chosen < len(q["o"]) else None
        correct = chosen == q["a"]
        score += correct
        t = topics.setdefault(q["t"], {"right": 0, "total": 0})
        t["total"] += 1
        t["right"] += int(correct)
        review.append({
            "question": q["q"], "options": q["o"], "chosen": chosen,
            "correct_index": q["a"], "is_correct": correct,
            "topic": q["t"], "explanation": q["e"],
        })

    total = len(questions)
    pct = round(100 * score / total)
    weak = [t for t, v in topics.items() if v["right"] < v["total"]]
    strong = [t for t, v in topics.items() if v["right"] == v["total"]]

    with _lock:
        db = load_results()
        student = db.setdefault(name.lower(), {"name": name, "attempts": []})
        previous = [a for a in student["attempts"]
                    if a["subject"] == subject and a["chapter"] == chapter]
        prev = previous[-1] if previous else None
        best_prev = max((a["percent"] for a in previous), default=None)
        student["attempts"].append({
            "subject": subject, "chapter": chapter, "score": score, "total": total,
            "percent": pct, "weak": weak, "time": int(time.time()),
        })
        save_results(db)

    # Improvement report
    plan = []
    if prev is not None:
        diff = pct - prev["percent"]
        if diff > 0:
            plan.append(f"Great progress: you improved by {diff}% since your last attempt on this chapter.")
        elif diff < 0:
            plan.append(f"Your score dropped by {abs(diff)}% since last time. Re-read the explanations below and try again.")
        else:
            plan.append("Your score matches your last attempt. Focus on the weak topics to move ahead.")
        fixed = [t for t in prev.get("weak", []) if t in strong]
        if fixed:
            plan.append("Topics you have now mastered: " + ", ".join(fixed) + ".")
    else:
        plan.append("This is your first attempt on this chapter. Use it as your baseline.")

    if weak:
        plan.append("Revise these topics first: " + ", ".join(weak) + ".")
        plan.append("For each wrong answer, read the explanation, then solve 3-5 similar problems from your textbook (NCERT) without looking at the solution.")
    if strong:
        plan.append("Strong topics: " + ", ".join(strong) + ". Keep them fresh with a quick revision before exams.")

    if pct >= 80:
        nxt = "You are ready to move to the next chapter or try another subject."
    elif pct >= 50:
        nxt = "Retake this quiz after revising the weak topics and aim for 80% or more."
    else:
        nxt = "Go back to the chapter notes, revise the basics and attempt the quiz again."
    plan.append(nxt)

    return {
        "score": score, "total": total, "percent": pct, "level": level_for(pct),
        "review": review,
        "topics": [{"topic": t, **v} for t, v in topics.items()],
        "weak": weak, "strong": strong, "plan": plan,
        "previous_percent": prev["percent"] if prev else None,
        "best_previous": best_prev,
        "attempt_history": [a["percent"] for a in previous] + [pct],
    }


def public_quiz(subject, chapter):
    """Questions without answers, in shuffled order (ids stay stable)."""
    items = [{"id": i, "q": q["q"], "o": q["o"], "t": q["t"]}
             for i, q in enumerate(BANK[subject][chapter])]
    random.shuffle(items)
    return items


# --------------------------------------------------------------------------
# HTTP server
# --------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    server_version = "SmartQuiz/1.0"

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj))

    def do_GET(self):
        url = urlparse(self.path)
        qs = parse_qs(url.query)
        if url.path == "/":
            return self._send(200, INDEX_HTML, "text/html")
        if url.path == "/api/catalog":
            return self._json(200, {s: list(c.keys()) for s, c in BANK.items()})
        if url.path == "/api/quiz":
            s, c = qs.get("subject", [""])[0], qs.get("chapter", [""])[0]
            if s in BANK and c in BANK[s]:
                return self._json(200, {"subject": s, "chapter": c, "questions": public_quiz(s, c)})
            return self._json(404, {"error": "Unknown subject or chapter"})
        if url.path == "/api/history":
            name = qs.get("name", [""])[0].strip().lower()
            with _lock:
                student = load_results().get(name)
            return self._json(200, student or {"name": name, "attempts": []})
        self._json(404, {"error": "Not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/submit":
            return self._json(404, {"error": "Not found"})
        try:
            length = min(int(self.headers.get("Content-Length", 0)), 100_000)
            payload = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self._json(400, {"error": "Invalid JSON"})
        name = str(payload.get("name", "")).strip()[:40] or "Student"
        s, c = payload.get("subject"), payload.get("chapter")
        answers = payload.get("answers") if isinstance(payload.get("answers"), dict) else {}
        if s not in BANK or c not in BANK[s]:
            return self._json(404, {"error": "Unknown subject or chapter"})
        self._json(200, grade(name, s, c, answers))

    def log_message(self, fmt, *args):
        pass  # keep the console quiet


INDEX_HTML = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Smart AI Learning Quiz - Class 11</title>
<style>
  :root { --bg:#f4f6fb; --card:#fff; --ink:#1d2433; --muted:#667085; --brand:#4f46e5;
          --ok:#12805c; --okbg:#e6f6ef; --bad:#b42318; --badbg:#fdecea; --line:#e4e7ee; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--ink); }
  header { background:linear-gradient(135deg,#4f46e5,#7c3aed); color:#fff; padding:28px 16px; text-align:center; }
  header h1 { margin:0 0 4px; font-size:1.6rem; } header p { margin:0; opacity:.9; }
  main { max-width:760px; margin:-18px auto 40px; padding:0 14px; }
  .card { background:var(--card); border-radius:14px; padding:22px; margin-bottom:16px; box-shadow:0 2px 10px rgba(20,30,60,.07); }
  label { display:block; font-weight:600; margin:14px 0 6px; }
  input, select { width:100%; padding:11px 12px; border:1px solid var(--line); border-radius:9px; font-size:1rem; background:#fff; color:var(--ink); }
  button { cursor:pointer; border:0; border-radius:9px; padding:12px 20px; font-size:1rem; font-weight:600; background:var(--brand); color:#fff; margin-top:18px; }
  button.secondary { background:#eceefe; color:var(--brand); margin-left:8px; }
  button:disabled { opacity:.5; cursor:not-allowed; }
  .q { padding:16px 0; border-bottom:1px solid var(--line); } .q:last-child { border-bottom:0; }
  .q h3 { margin:0 0 4px; font-size:1.02rem; } .tag { font-size:.78rem; color:var(--muted); margin-bottom:10px; }
  .opt { display:block; padding:10px 12px; border:1px solid var(--line); border-radius:9px; margin:7px 0; cursor:pointer; font-weight:400; }
  .opt:hover { border-color:var(--brand); } .opt input { width:auto; margin-right:8px; }
  .bar { height:8px; background:#e9ebf3; border-radius:99px; overflow:hidden; } .bar > div { height:100%; background:var(--brand); transition:width .3s; }
  .score { text-align:center; } .score .big { font-size:3.2rem; font-weight:800; color:var(--brand); }
  .pill { display:inline-block; padding:4px 12px; border-radius:99px; background:#eceefe; color:var(--brand); font-weight:600; }
  .row { display:flex; align-items:center; gap:10px; margin:8px 0; font-size:.93rem; } .row .name { flex:0 0 200px; } .row .bar { flex:1; }
  .ok { background:var(--okbg); border-left:4px solid var(--ok); } .bad { background:var(--badbg); border-left:4px solid var(--bad); }
  .rev { padding:12px 14px; border-radius:9px; margin:10px 0; } .rev small { color:var(--muted); display:block; margin-top:6px; }
  ul { padding-left:20px; } li { margin:6px 0; } .hist { display:flex; align-items:flex-end; gap:8px; height:90px; margin-top:8px; }
  .hist div { flex:1; background:var(--brand); border-radius:6px 6px 0 0; color:#fff; font-size:.75rem; text-align:center; min-height:16px; }
  .hidden { display:none; } .muted { color:var(--muted); font-size:.9rem; }
  @media (max-width:560px){ .row{flex-wrap:wrap;} .row .name{flex:1 0 100%;} }
</style>
</head>
<body>
<header>
  <h1>Smart AI Learning Quiz</h1>
  <p>Class 11 &middot; Physics &middot; Chemistry &middot; Maths</p>
</header>
<main>
  <section id="start" class="card">
    <h2 style="margin-top:0">Start a quiz</h2>
    <label for="name">Your name</label>
    <input id="name" placeholder="e.g. Aarav" maxlength="40">
    <label for="subject">Subject</label>
    <select id="subject"></select>
    <label for="chapter">Chapter</label>
    <select id="chapter"></select>
    <button id="go">Start quiz (5 questions)</button>
    <p class="muted">Your results are saved by name so the app can track your improvement across attempts.</p>
  </section>

  <section id="quiz" class="card hidden">
    <div style="display:flex;justify-content:space-between;align-items:center">
      <strong id="qtitle"></strong><span class="muted" id="qcount"></span>
    </div>
    <div class="bar" style="margin:10px 0 4px"><div id="progress" style="width:0"></div></div>
    <div id="questions"></div>
    <button id="submit">Submit quiz</button>
    <button class="secondary" id="cancel">Cancel</button>
  </section>

  <section id="result" class="hidden">
    <div class="card score">
      <div class="muted" id="rtitle"></div>
      <div class="big" id="rscore"></div>
      <div class="pill" id="rlevel"></div>
    </div>
    <div class="card"><h3 style="margin-top:0">Your improvement plan</h3><ul id="plan"></ul>
      <div id="histwrap" class="hidden"><div class="muted">Your attempts on this chapter (%)</div><div class="hist" id="hist"></div></div></div>
    <div class="card"><h3 style="margin-top:0">Topic-wise performance</h3><div id="topics"></div></div>
    <div class="card"><h3 style="margin-top:0">Answer review</h3><div id="review"></div>
      <button id="again">Retake this chapter</button><button class="secondary" id="home">Choose another chapter</button></div>
  </section>
</main>

<script>
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let catalog = {}, current = null;

function show(id) { ['start','quiz','result'].forEach(x => $(x).classList.toggle('hidden', x !== id)); window.scrollTo(0,0); }

async function init() {
  catalog = await (await fetch('/api/catalog')).json();
  $('subject').innerHTML = Object.keys(catalog).map(s => `<option>${esc(s)}</option>`).join('');
  fillChapters();
  $('name').value = localStorage.getItem('quizName') || '';
}
function fillChapters() {
  $('chapter').innerHTML = catalog[$('subject').value].map(c => `<option>${esc(c)}</option>`).join('');
}
$('subject').onchange = fillChapters;

async function startQuiz() {
  const name = $('name').value.trim();
  if (!name) { alert('Please enter your name.'); $('name').focus(); return; }
  localStorage.setItem('quizName', name);
  const subject = $('subject').value, chapter = $('chapter').value;
  const res = await fetch(`/api/quiz?subject=${encodeURIComponent(subject)}&chapter=${encodeURIComponent(chapter)}`);
  const data = await res.json();
  current = { name, subject, chapter, questions: data.questions, answers: {} };
  $('qtitle').textContent = `${subject}: ${chapter}`;
  $('questions').innerHTML = data.questions.map((q, n) => `
    <div class="q"><h3>${n+1}. ${esc(q.q)}</h3><div class="tag">Topic: ${esc(q.t)}</div>
    ${q.o.map((o, i) => `<label class="opt"><input type="radio" name="q${q.id}" value="${i}"> ${esc(o)}</label>`).join('')}</div>`).join('');
  document.querySelectorAll('#questions input').forEach(inp => inp.onchange = () => {
    current.answers[inp.name.slice(1)] = Number(inp.value); updateProgress();
  });
  updateProgress(); show('quiz');
}
function updateProgress() {
  const done = Object.keys(current.answers).length, total = current.questions.length;
  $('qcount').textContent = `${done}/${total} answered`;
  $('progress').style.width = (100 * done / total) + '%';
}
async function submitQuiz() {
  const left = current.questions.length - Object.keys(current.answers).length;
  if (left && !confirm(`${left} question(s) unanswered. Submit anyway?`)) return;
  $('submit').disabled = true;
  const res = await fetch('/api/submit', { method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ name: current.name, subject: current.subject, chapter: current.chapter, answers: current.answers }) });
  const r = await res.json();
  $('submit').disabled = false;
  renderResult(r);
}
function renderResult(r) {
  $('rtitle').textContent = `${current.subject}: ${current.chapter}`;
  $('rscore').textContent = `${r.score} / ${r.total}  (${r.percent}%)`;
  $('rlevel').textContent = r.level;
  $('plan').innerHTML = r.plan.map(p => `<li>${esc(p)}</li>`).join('');
  $('histwrap').classList.toggle('hidden', r.attempt_history.length < 2);
  $('hist').innerHTML = r.attempt_history.map((p, i) =>
    `<div style="height:${Math.max(p,12)}%">${p}%<br>#${i+1}</div>`).join('');
  $('topics').innerHTML = r.topics.map(t => {
    const pct = Math.round(100 * t.right / t.total);
    return `<div class="row"><span class="name">${esc(t.topic)}</span><div class="bar"><div style="width:${pct}%"></div></div><span>${t.right}/${t.total}</span></div>`;
  }).join('');
  $('review').innerHTML = r.review.map((x, n) => `
    <div class="rev ${x.is_correct ? 'ok' : 'bad'}">
      <strong>${n+1}. ${esc(x.question)}</strong>
      <div>Your answer: ${x.chosen === null ? '<em>not answered</em>' : esc(x.options[x.chosen])}</div>
      ${x.is_correct ? '' : `<div>Correct answer: <strong>${esc(x.options[x.correct_index])}</strong></div>`}
      <small>${esc(x.explanation)}</small></div>`).join('');
  show('result');
}
$('go').onclick = startQuiz;
$('submit').onclick = submitQuiz;
$('cancel').onclick = () => show('start');
$('again').onclick = startQuiz;
$('home').onclick = () => show('start');
init();
</script>
</body>
</html>
'''


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Smart AI Learning Quiz running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
