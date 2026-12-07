# Smart AI Learning Quiz (Class 11)

A lightweight Python web app where students take chapter-wise quizzes in **Physics**, **Chemistry** and **Maths** (Class 11), then get their score and a personalised improvement plan.

- 3 subjects, 3 chapters each, 5 questions per chapter (45 questions)
- Server-side grading: correct answers are never sent to the browser before submission
- Instant score, performance level and answer review with explanations
- "Smart" analysis: topic-wise strengths and weaknesses, a study plan, and comparison with your previous attempt on the same chapter
- Progress tracking by student name (saved in `data/results.json`)
- **No dependencies**: standard library only, Python 3.8+

## Chapters

| Subject | Chapters |
|---|---|
| Physics | Units and Measurements, Motion in a Straight Line, Laws of Motion |
| Chemistry | Some Basic Concepts of Chemistry, Structure of Atom, Classification of Elements and Periodicity |
| Maths | Sets, Trigonometric Functions, Permutations and Combinations |

## Run it

```bash
git clone https://github.com/<your-username>/smart-ai-quiz.git
cd smart-ai-quiz
python app.py
```

Open http://127.0.0.1:8000 in your browser.

Optional environment variables: `HOST` (default `127.0.0.1`) and `PORT` (default `8000`).

## How the improvement analysis works

Every question is tagged with a topic. After submission the app:

1. Scores the quiz and assigns a level (Excellent / Good / Needs practice / Needs revision)
2. Groups results by topic to find weak and strong areas
3. Compares with your last attempt on the same chapter (improved, dropped or same)
4. Builds a plan: topics to revise first, practice advice and a recommended next step

## Add or edit questions

Questions live in the `BANK` dictionary in `app.py`:

```python
Q("Question text?", ["A", "B", "C", "D"], 1, "Topic name", "Explanation shown in review")
```

The number `1` is the index (0-3) of the correct option. Keep 5 questions per chapter, or any number you like; the app adapts.

## Project structure

```
app.py        # server, question bank, grading and UI (single file)
README.md
.gitignore
data/         # created at runtime, stores results.json (git-ignored)
```

## Ideas for next steps

- Move questions to JSON/SQLite and add more chapters
- Add a timer and shuffled options
- Plug in an LLM API to generate fresh questions and personalised explanations

## License

MIT
