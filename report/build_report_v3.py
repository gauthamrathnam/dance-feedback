"""build_report_v3.py: write the final report as a Word file laid out like an IEEE conference paper.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\report_figures.py          (figures 1 and 2)
    .venv\\Scripts\\python.exe tools\\validation_figures.py      (figures 3 and 4)
    .venv\\Scripts\\python.exe report\\build_report_v3.py

Writes report/report_v3.docx. The text lives in this file so that numbers can be checked against report/figures/.
The file is built inside the official IEEE conference template, using the template's own styles for every paragraph.
The template is IEEE's and is not in the public copy: download the Word conference template (US letter) from
ieee.org, save it as report/ieee_template/template.docx, and re-save it once with report/resave_template.ps1.
"""
import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

HERE = Path(__file__).resolve().parent
N = json.loads((HERE / "figures" / "numbers.json").read_text(encoding="utf-8"))
P = {g: N["planted"][g] for g in N["planted"]}
TEMPLATE = HERE / "ieee_template" / "template.docx"      # the official IEEE conference template, re-saved by resave_template.ps1
doc = Document(TEMPLATE)
body = doc.element.body
final = body.find(qn("w:sectPr"))                         # the page set-up of the last section: letter page, IEEE margins
for child in list(body):
    if child is not final:
        body.remove(child)                                # every sample paragraph of the template goes; its styles stay
counter = {"fig": 0, "tab": 0}


def columns(sect, n):
    cols = sect.find(qn("w:cols"))
    for key in list(cols.attrib):
        del cols.attrib[key]
    if n > 1:
        cols.set(qn("w:num"), str(n))
    cols.set(qn("w:space"), "360" if n > 1 else "720")


columns(final, 2)                                         # the body of the paper is in two columns, as in the template


def styled(style, text="", highlight=False, italic=None):
    p = doc.add_paragraph(style=style)
    if text:
        r = p.add_run(text)
        if italic is not None:
            r.italic = italic
        if highlight:
            r.font.highlight_color = 7
    return p


def para(text, highlight=False):
    return styled("Body Text", text, highlight)


def section(title):
    styled("Heading 1", title)                            # the template numbers these I, II, III itself


def sub(title):
    styled("Heading 2", title.split(". ", 1)[1])          # the template letters these A, B, C itself


def figure(name, caption, width=3.3):
    p = styled("Normal"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.keep_with_next = True              # a figure is never parted from its caption
    p.add_run().add_picture(str(HERE / "figures" / name), width=Inches(width))
    counter["fig"] += 1
    styled("figure caption", caption)                     # "Fig. n." is added by the template's style


def table(rows, caption, widths=None):
    counter["tab"] += 1
    styled("table head", caption).paragraph_format.keep_with_next = True     # "TABLE n" is added by the template's style
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.alignment = 1
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:space"), "0"); e.set(qn("w:color"), "auto")
        borders.append(e)
    t._tbl.tblPr.append(borders)
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            cell = t.cell(i, j); cell.text = ""
            q = cell.paragraphs[0]; q.style = doc.styles["table col head" if i == 0 else "table copy"]
            parts = str(text).split("\u2011")              # "\u2011" in the text: a hyphen Word may not break the line at
            for n, part in enumerate(parts):
                r = q.add_run(part)
                if n < len(parts) - 1:
                    r._r.append(OxmlElement("w:noBreakHyphen"))
            q.paragraph_format.keep_with_next = i < len(rows) - 1     # the whole table stays in one column
            q.alignment = WD_ALIGN_PARAGRAPH.LEFT if (j == 0 and i > 0) else WD_ALIGN_PARAGRAPH.CENTER
            if widths:
                cell.width = Inches(widths[j])
    styled("Normal")


def two_columns():
    """End the one-column part (title and author) here: the paragraph just written carries that section's page set-up."""
    import copy
    one = copy.deepcopy(final); columns(one, 1)
    kind = one.find(qn("w:type"))
    if kind is None:
        kind = OxmlElement("w:type"); one.insert(0, kind)
    kind.set(qn("w:val"), "continuous")
    for ref in one.findall(qn("w:footerReference")) + one.findall(qn("w:headerReference")):
        one.remove(ref)
    doc.paragraphs[-1]._p.get_or_add_pPr().append(one)
    kind = final.find(qn("w:type"))
    if kind is None:
        kind = OxmlElement("w:type"); final.insert(0, kind)
    kind.set(qn("w:val"), "continuous")



HL = True
# ---- title block (one column): as the author filled it in ----
styled("paper title", "Move-by-Move Feedback on a Learner's Dance Video from Pretrained Pose Models")
a = styled("Author")
for k, (line, slant) in enumerate([("Gautham Rathnam", False), ("DATASCI 507", True), ("University of Michigan", True),
                                   ("Ann Arbor, MI, USA", False), ("grathnam@umich.edu", False)]):
    r = a.add_run(line); r.italic = slant
    if k < 4:
        r.add_break()
a.paragraph_format.space_after = Pt(14)
two_columns()

# ---- abstract: the author's opening sentences, results brought up to date ----
a = styled("Abstract")
r = a.add_run("Abstract"); r.italic = True
a.add_run("—Beginners who learn a dance from a video have no feedback on their timing or form. This project builds a tool that compares "
          "a learner's phone video with a choreographer's reference video of the same routine and labels each move correct, late, early, "
          "wrong or missing, naming the body part and the time. Two pretrained Hugging Face models, RT-DETR and ViTPose, turn each video "
          "into 17 body key points per frame. Moves are found as stops in body speed, the videos are aligned by their music, and the "
          "learner's stops are matched to the reference's poses by dynamic programming. The first grader compares each end pose with a "
          "weighted average over limbs and joints. I reviewed four training videos move by move and found that it agreed with 47 of my 65 "
          "verdicts: it was right on timing, extra moves and swapped limbs, but never saw a single limb held out of place. A second "
          "grader adds per-limb checks shaped by that review and agrees with 64 of 65. ")
a.add_run("On three held-out videos, judged blind and counted move by move (48 verdicts), the graders agreed with only 16 and 22: two learners skipped a move and danced a "
          "beat ahead, and a rule that removed each dancer's usual gap to the music then called their early moves on time. Timing moves "
          "against the music raised agreement to 34 and 36. ")
a.add_run("The project was built with a large language model as coding partner, and the paper also reports how that collaboration "
          "worked: what the model did unprompted, where I overruled it, and what the work demanded of me.")
k = styled("Keywords"); r = k.add_run("Keywords"); r.italic = True
k.add_run("—pose estimation, dance, sequence alignment, dynamic programming, human-AI collaboration")

# ================= I =================
section("Introduction")
sub("A. Background and motivation")
para("Hundreds of students across the country try out for Bollywood Dance Teams year-round. Oftentimes, they are given a tryout video by "
     "choreographers. The choreographer films themselves dancing to music on the phone, and that video is given to prospects to imitate. "
     "The prospect practices alone, films themselves, and flips between the two videos to judge whether their moves and timing match. The "
     "prospect uses their own judgement to determine how well their video lines up, and turns it in to be judged. As a former dancer in "
     "high school and college, I’ve experienced this process many times. I wanted to make an application that gives unexperienced dancers "
     "feedback so that they can improve faster by themselves.")
sub("B. Project goal")
para("The goal is a tool that takes a choreographer’s reference video and a learner’s video of the same routine, and grades each "
     "learner’s move based on timing and form. The scope is narrow on purpose: one dancer per video, a routine of about 10 seconds, a "
     "fixed phone, and the dancer facing it. A second goal emerged during the work: to be able to measure whether a change to the tool "
     "makes it better, without relying on my eye alone.")
sub("C. Contributions")
para("This paper contributes (1) a pipeline from two phone videos to move-by-move feedback that uses two pretrained models and trains "
     "none; (2) two graders, and the rules that a choreographer's review of real videos added to the second; and (3) an account of "
     "building the system with a large language model, including where its suggestions were kept and where they were rejected.")

# ================= II =================
section("Related Work")
para("SyncUp by Zhou et al. [2] is the closest prior system. It estimates 2D poses from practice videos and reports pose similarity and "
     "time lag between dancers of a group. It scores stretches of video for synchronised groups, while this tool compares one learner with "
     "a reference move by move. Chen [1] tracks dance movement in a multimodal immersive system and argues that vision alone falls short "
     "for fast dances covering a large space; the scope here avoids that case, since the dancer stays in place in front of a fixed phone.")
para("Current pose pipelines are top-down: a detector finds the person and a pose model locates keypoints inside the box. RT-DETR [3] is "
     "a real-time transformer detector that needs no non-maximum suppression, and ViTPose [4] pairs a plain vision transformer backbone "
     "with a light decoder for 17 COCO keypoints. Matching two ordered sequences while allowing gaps is the alignment problem that "
     "Needleman and Wunsch [5] solved with dynamic programming; the same idea matches a learner's stops to the reference's poses here.")

# ================= III =================
section("Method")
sub("A. Problem formulation")
para("No model is trained. Input: a reference video and a learner video of the same routine and song, plus the choreographer's hand "
     "marks for where each of the K reference moves ends (K = 16). Output: for each reference move a label in {correct, late, early, "
     "wrong, missing}, a timing error in seconds and the limb to watch; any extra stop of the learner is reported as an added move. A "
     "move is the motion between two stops, where a stop is the moment the dancer settles into a pose.")
sub("B. Data")
para("The data are phone videos of one routine that I choreographed: my reference (8.2 s, 16 moves), five learners' attempts (L1 to L5) "
     "and two further takes of my own (C1 with the phone on the floor, C2 with it raised). All are 1080 x 1920 pixels at about 30 frames "
     "per second with the song audible. Four videos (C1, C2, L1, L2) form the training set: I reviewed them with the graders' labels "
     "visible and changed the rules in response. The validation set is L3, L4 and L5 ")
doc.paragraphs[-1].add_run("and one new take of my own, V1, ")
doc.paragraphs[-1].add_run("judged with the labels hidden after the code was frozen. The videos are in the repository (data/videos), shared "
                           "with every dancer's permission; learners' keypoints can be recomputed from them.")
sub("C. Pipeline")
figure("fig1_pipeline.png", "The pipeline. Shaded boxes are the pretrained Hugging Face models.")
para("Pose extraction. RT-DETR finds the dancer in every frame and ViTPose-Base returns 17 keypoints with a confidence each; the "
     "checkpoints are PekingU/rtdetr_r50vd_coco_o365 and usyd-community/vitpose-base-simple. Readings with confidence under 0.5 are filled in "
     "from their neighbours in time; tracks are smoothed over 7 frames, centred on the hips and divided by torso length, which removes "
     "body size and distance from the camera. A selfie and a rear camera differ by a left-right flip, which is undone.")
para("Stops, music and matching. Body speed is the mean speed of the body joints, and a stop is a local minimum that stands out by at "
     "least 0.15 torso lengths per second. The two soundtracks are aligned by cross-correlating their note-onset patterns, which gives "
     "each reference pose an expected time in the learner's video. Dynamic programming then pairs the learner's stops with the "
     "reference's poses in order at the lowest total cost; an unpaired pose is a missing move and an unpaired stop an added one.")
sub("D. Original grader")
para("A pose is described by 8 limb directions and 8 joint angles. For each move, every limb and joint gets a weight from how far it "
     "turns in the reference's own move: w = 0.25 + (turn / 45°), capped at 1.25. The learner's difference from the reference at the end "
     "pose is averaged with these weights, once over limbs and once over joints, and d is the mean of the two. A move is wrong if d "
     "exceeds 35°, or if a limb the move is about covers less than a third of its path. It is late or early if it arrives more than 0.15 s from where the music puts the reference's arrival. A steady gap "
     "between the learner and the music is removed first only when it is itself within 0.15 s (Section IV-C).")
para("The weights state my intention: for an amateur, getting the moving parts of a move right matters more than the exact position of "
     "every body part. The cost is that a part which should stay still counts least, so an error there can hide in the average.")
sub("E. One-limb grader")
para("The original's verdict is kept and three per-limb questions are added at the end pose. (1) Is any single limb more than 50° from "
     "the reference's? (2) Where the reference's elbow or knee is straight (165° or more), is the learner's bent 24° or more beyond it? A "
     "straight limb has one right answer, so it gets a tighter limit than a limb's direction. (3) Is this the same error as on the move "
     "before? A held error, such as a hand that should stay on the hip, is graded wrong once, where it starts, and then carried as a note "
     "on each later move for as long as the reference holds that limb still. A limb is judged only if it appears at least 0.4 of its "
     "usual length in both videos, so a limb pointing at the camera is skipped.")
sub("F. A pose passed without stopping")
para("If the learner has no stop for a pose, the original grader looked for a moment at which the average difference came within 35° "
     "and accepted the move. Going from pose 4 straight to pose 6 takes a dancer past something like pose 5, so this accepted a move that "
     "was never danced. Now such a pose is missing if any limb is more than 45° off in passing, and that moment still serves as "
     "the starting line for timing the next move.")

# ================= IV =================
section("Experiments and Results")
sub("A. Setup and protocol")
para("The code is Python: PyTorch and Hugging Face transformers run the two models, OpenCV and PyAV read video and audio, NumPy and "
     "SciPy do the comparison, and pytest runs the checks. Pose extraction took 3.0 to 5.7 minutes per video on a laptop CPU; grading "
     "from saved keypoints takes seconds. I judged every video in a side-by-side page that plays reference and learner in step with the "
     "music and stops on each move's end pose. A verdict is one label per reference move plus one per extra move. A grader agrees with "
     "me when its label equals mine; a carried note on a held error counts as agreement, because that is how I want a dancer to hear it.")
sub("B. Training videos")
table([["Video", "Verdicts", "Original", "One-limb"], ["C1 (mine)", "16", "11", "16"], ["C2 (mine)", "16", "11", "16"],
       ["L1", "17", "13", "16"], ["L2", "16", "12", "16"], ["All", "65", "47", "64"],
       ["Mistakes I found", "33", "15", "33"], ["Moves I called correct", "32", "32", "31"]],
      "Verdicts That Agree With Mine, Training Videos", widths=[1.25, 0.6, 0.6, 0.65])
figure("fig5_move5.png", "Move 5 of take C2, limb by limb. My right hand was off my hip: the forearm is 57° off, but the weighted average "
                         "is 20° and the limit 35°, so the original grader passes the move.")
para("Table I gives the agreement. The original grader never flagged a move I called correct, and it matched me on every timing call, "
     "extra move and swapped arm or leg. All 18 of its misses fall on one error: in all four videos the right hand is off the hip "
     "from move 5 to move 9, the forearm reads over 50° off where the error starts, and the average hides it (Fig. 2). The one-limb grader reports that "
     "error where it starts and carries it through the hold. Its single disagreement is a false alarm (L1, move 3): the limb was within "
     "43° a tenth of a second before the judged frame and 56° at it.")
para("Three rules came from this review. L1 never pauses at move 5, and the forearm is 55° off in passing; the original called it "
     "correct, I called it skipped (Section III-F). L2 lifts and bends the left leg at move 7 where mine is straight; the thigh read 49° "
     "off, one degree under the limit, while the knee was 126° against my 177° (question 2 of Section III-E). And the hand on the hip "
     "showed that a held error should be said once and then noted, not graded wrong five times (question 3).")
sub("C. Validation videos")
table([["Video", "Moves", "Orig.", "One\u2011limb", "Orig. after", "One\u2011limb after"], ["L4", "16", "4", "4", "14", "12"],
       ["L5", "16", "1", "2", "9", "8"], ["V1 (mine)", "16", "11", "16", "11", "16"], ["All", "48", "16", "22", "34", "36"]],
      "Verdicts That Agree With Mine, Validation Videos, Before and After the Timing Fix", widths=[0.72, 0.5, 0.46, 0.62, 0.48, 0.62])
para("I judged L3, L4, L5 and V1 with the labels hidden and the code frozen. On V1 the result repeats the training videos: the original "
     "grader passes the hand held off the hip at moves 5 to 9 and the one-limb grader reports it. On L4 and L5 both graders failed "
     "(Table II). Each learner skips move 5 and then dances about one beat ahead of the music (Fig. 3). Timing was judged after subtracting the "
     "learner's usual gap to the music, the median over the moves; for these two the median is the early stretch (0.43 s early), so "
     "most of the early moves were called correct and seven of the eight opening moves, which were closer to the music, were called late.")
figure("fig6_timing.png", "When each move's end pose arrived against the music; the band is the 0.15 s tolerance. L4 and L5 skip "
                          "move 5, then run about 0.4 s ahead. The frozen code timed each dancer from that dancer's usual gap "
                          "(dashed), so the early stretch read as on time. Filled marker: a move I judged early or late. Hollow: "
                          "on time. Cross: a move I did not see danced.")
para("The language model had seen this pattern in the graders' numbers the day before and had sealed it in a note so that my judging "
     "would stay blind (Section VI-B). My verdicts matched its prediction. I then changed one rule: the usual gap is removed only when "
     "it is within the 0.15 s tolerance; otherwise moves are timed against the music. The last two columns of Table II were measured "
     "after that change. They are not a blind test for L4 and L5, since the change was made with their verdicts in view. No label on "
     "the training videos or on V1 changed. Fig. 4 shows every label before and after.")
figure("fig7_grid.png", "Every move of the validation videos: my blind verdict, and each grader's label before and after the timing fix. "
                        "A boxed cell differs from my verdict; the count at the right is the number that agree (Table II). "
                        "V1's labels were the same before and after.")
table([["Cause", "Orig.", "One\u2011limb"], ["Timing called off where I saw it right", "4", "4"],
       ["Stops paired with the wrong poses", "3", "3"], ["Unreached pose called wrong, not missing", "1", "1"],
       ["Limb error not reported", "6", "0"], ["Limb flagged on a move I called early", "0", "4"], ["All", "14", "12"]],
      "Disagreements Left After the Timing Fix, by Cause", widths=[2.15, 0.5, 0.72])
para("Table III sorts what still disagrees. Four are timing calls: three moves measured 0.16 to 0.18 s off the music, "
     "just outside the tolerance, and L4's last pose measured 0.36 s late; I saw all four as on time. Around L5's second skipped move "
     "the matching pairs stops with the wrong poses: an early move is called on time, the next is reported missing, and the one I saw "
     "skipped is reported as danced. L5's last pose, never reached, is called wrong. The one-limb grader's four limb flags fall on moves I called early without "
     "faulting the form; two of them read 50° and 51°, at the limit. L3 is in neither table: L3 falls a full move behind and nearly "
     "every pose is wrong, so with little shape to match on, the stops are paired by the clock with later poses, and moves I judged "
     "late are reported early or missing.")
sub("D. Planted mistakes")
para("A second measuring stick was built before any learner was judged: the reference's keypoints are edited to plant one known change "
     "at a time, giving 539 synthetic learners, of which 189 carry a clear mistake and 97 a harmless change. On these the original "
     "grader catches 67 of 189 mistakes and the one-limb grader 128, both leaving 95 of 97 harmless cases alone. The first version of "
     "the one-limb grader scored the same; the rules added after the reviews changed none of these counts. "
     "Planted cases reuse my own body, so they test the logic of a rule and not how it copes with another person.")

# ================= V =================
section("Discussion")
sub("A. Which error to prefer")
para("I would rather a move be flagged wrongly, so that the dancer looks at it and dismisses it, than have a real mistake pass unseen. "
     "A false alarm costs a second look; a miss teaches the wrong thing. That said, a tool that flags most moves is too overwhelming to "
     "use. A third grader that checked every limb through the whole move caught 185 of 189 planted mistakes but called 8 to 14 of 16 "
     "moves wrong for every real learner, including moves I judged fine, and I dropped it.")
sub("B. The right threshold depends on the dancer")
para("With the straight-joint limit at 15°, the one-limb grader flagged L1's left knee at move 9: bent 16° at the end of the move and "
     "straight 0.2 s later. The flag is technically right, and so is the move. It is a difference between bodies that I would let go for "
     "a beginner and would flag for a professional, where far more exactness is expected. I set the limit to 24°, the lowest value at "
     "which no training verdict changes. One number cannot serve both audiences; a strictness setting that moves the limits together is "
     "the natural next step.")
sub("C. Limitations")
para("The data are one routine, one reference dancer and one judge. The training review was not blind, and every limit (35°, 50°, 24°, "
     "0.15 s) was set by hand on this dance; whether they carry over to another style is untested. Agreement on the training videos is "
     "high partly because the rules were shaped on them. Poses are 2D, so movement towards the camera is out of scope, as the proposal "
     "stated. Two things I saw are not caught: arms and legs landing out of time with each other (a timing check on limb groups was "
     "tried and was too noisy, since my own takes differ from my reference by 0.3 s on moves I called correct), and an error just under "
     "a limit. The song must be audible in both videos. The tool finds a reference's moves on its own but merged two of my 16, so a small local page lets the choreographer correct the marks. A second command grades every video in a folder and writes a page that plays each learner beside the reference, move by move.")

# ================= VI =================
section("Working With Generative AI")
sub("A. Division of work")
para("I used Claude (Anthropic; the Fable model) in two ways: the chat interface, and Claude Code, an agent that reads and runs code on "
     "my computer. The idea, the choreography, the videos, the hand marks, the start-and-stop design of a move, and every judgment of a "
     "dancer are mine. Claude wrote the code, ran the experiments, kept a journal and lessons for me, and drafted this report, which I "
     "revised. This was my first real programming project.")
sub("B. What the model did unprompted")
para("After long iteration in chat I pasted the whole history into Claude Code and asked it to take over and plan. Two things it did "
     "on its own surprised me. It built the planted-mistake test of Section IV-D and graded my grader against it. And before I judged "
     "the learners it withheld a finding from me: \"I found something about the timing of particular moves of particular learners. "
     "Knowing it would colour your blind judgments, so it is in [a sealed file]. Please open it only after the judging is done.\" It "
     "also proposed the every-limb grader of Section V-A, which scored best on its own test and worst on real dancers.")
sub("C. Where I steered")
para("The rules that survived came from my eye on real videos, not from the model's tests. I saw that L1 skips move 5, proposed that a "
     "pose without a stop is missing, and then that the next move should be timed from where the dancer is when the pose was due. I proposed "
     "the tighter limit for straight limbs, chose its value, and took it back from 15° to 24°. I rejected the every-limb grader and a "
     "limb-timing check after reviewing what they flagged. The model was most useful in between: it measured each idea on all videos "
     "within minutes, and its checks caught errors in both of us. My first rule called my own move 4 missing, because my reference has "
     "no clean stop there; the model found that and narrowed the rule. It also misreported some counts and corrected them, and once ran "
     "an experiment when I had only asked whether an idea made sense.")
sub("D. Two interfaces")
para("Claude Code was far better at producing a finished project and worked with more autonomy. The chat interface was far better at "
     "interactive visual explanations, which I needed in order to understand my own system: a step-by-step page for each grader, and "
     "drawings of what each 10° of difference looks like on an arm or a leg. Claude Code could build the same pages, but its first versions were less "
     "polished and its revisions more often had glitches.")
sub("E. Comprehension is the bottleneck")
para("Reading and understanding the model's output limited the quality of the work more than writing code did. Its default answers are "
     "long; I repeatedly had to ask for fewer words, and shaping how it answers to suit how I read became a skill of its own. More "
     "judged videos improved the grader each time, because each showed a case I had not thought of. Someone who knows dance, body "
     "tracking and code together would reach these rules faster than I did. It was tempting to let the model work without my "
     "understanding it, since the result looked all right. Whenever I took the time to understand, I had questions and ideas, and those "
     "produced the rules in this paper.")

# ================= VII =================
section("Conclusion")
para("Two pretrained models and no training are enough to turn two phone videos into move-by-move feedback. A weighted average over the "
     "end pose judges timing, extra moves and swapped limbs as I do, and misses one limb held out of place; three per-limb questions "
     "close that gap on the training videos. ")
doc.paragraphs[-1].add_run("On the three held-out videos I could count, the one-limb grader reported every limb error I had marked and four "
                           "that I had not. Timing failed for two learners who skipped a move and ran a beat ahead, until moves were "
                           "timed against the music; matching a dancer who falls out of sequence remains unsolved. ")
doc.paragraphs[-1].add_run("Future work: limits measured from the spread between several takes of the reference, a strictness setting "
                           "for the dancer's level, a check for limbs out of time with each other, and a second routine in another style.")

section(" Final Statement")       # the space keeps "VIII." off the title: the template's tab stop is too near for four letters
para("This was my first real introduction to programming. I know ML concepts very well through applied methods, but I often used tools "
     "with pre-written code to analyze datasets. Writing formulas for data cleaning and creating statistics models in Excel as a Business "
     "Analyst was the closest thing I did to coding. The primary reason I took this class was to get a foundation for coding as LLMs "
     "begin to 'rise to power', so to speak. I wanted to understand the foundations of the most important creation of our time, and I "
     "also wanted to answer the question \"What skills are useful in leveraging GenAI?\" The most important thing I learned was from this "
     "project. The most important skill seems to be the ability to comprehend logic amongst large systems. In that regard, I think "
     "learning to code is the most useful tool to develop this skill, so I'm glad I took this class. In addition, the ability to read and "
     "write is extremely important to comprehend Claude's outputs and process and to articulate your vision. Math of course is important "
     "to understand conceptually so you can comprehend code logic. When coding with LLMs, it can be easy to want to turn your brain off "
     "and let the LLM code the work without you fully understanding. Writing the code yourself allows you to absorb the base model logic "
     "easier, because you take your time and you create every single step. When that step is gone, you are now fully in a comprehension "
     "and ideation exercise as you read the LLM's outputs to fully understand the work that has been done, and the next step. It's "
     "extremely mentally taxing, especially when creating large systems. But I always had useful input and direction when I took the "
     "time to understand the code.")

styled("Heading 5", "References")
for ref in [
    "M. Chen, \"Study on accurate tracking of dance movements in a multimodal immersive system based on SLAM and U-Net,\" Entertainment Computing, vol. 59, art. 101188, 2026, doi: 10.1016/j.entcom.2026.101188.",
    "Z. Zhou, A. Xu, and K. Yatani, \"SyncUp: Vision-based practice support for synchronized dancing,\" Proc. ACM Interact. Mob. Wearable Ubiquitous Technol., vol. 5, no. 3, pp. 1–25, Sep. 2021, doi: 10.1145/3478120.",
    "Y. Zhao, W. Lv, S. Xu, J. Wei, G. Wang, Q. Dang, Y. Liu, and J. Chen, \"DETRs beat YOLOs on real-time object detection,\" in Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR), 2024, pp. 16965–16974, doi: 10.1109/CVPR52733.2024.01605.",
    "Y. Xu, J. Zhang, Q. Zhang, and D. Tao, \"ViTPose: Simple vision transformer baselines for human pose estimation,\" in Advances in Neural Information Processing Systems (NeurIPS), 2022, arXiv:2204.12484.",
    "S. B. Needleman and C. D. Wunsch, \"A general method applicable to the search for similarities in the amino acid sequence of two proteins,\" J. Mol. Biol., vol. 48, no. 3, pp. 443–453, 1970, doi: 10.1016/0022-2836(70)90057-4."]:
    styled("references", ref)

TITLE = "Move-by-Move Feedback on a Learner's Dance Video from Pretrained Pose Models"
props = doc.core_properties
props.title, props.author, props.subject, props.keywords, props.comments = TITLE, "Gautham Rathnam", "DATASCI 507 final project", "", ""
for part in doc.part.package.iter_parts():                # the template's "Company: IEEE" and placeholder title in the extended properties
    if str(part.partname) == "/docProps/app.xml":
        import re
        xml = part.blob.decode("utf-8")
        xml = re.sub(r"<Company>.*?</Company>", "<Company></Company>", xml)
        xml = xml.replace("Paper Title (use style: paper title)", TITLE.replace("'", "&apos;"))
        part._blob = xml.encode("utf-8")
doc.save(HERE / "report_v3.docx")
print("wrote", HERE / "report_v3.docx")
