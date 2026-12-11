# Lesson 2: Making two dancers comparable

**In one sentence.** Before comparing two dancers the tool throws away everything that is not dancing: where they stand in the picture, how big they look, and how long their arms are.

## Why it matters for a dance

A learner who stands closer to the phone is bigger in the picture. One who stands to the left has different x values for every joint. Neither is a mistake. If the tool compared raw pixel positions it would call every move of every learner wrong. So it re-measures each dancer in a way that only changes when the *dancing* changes.

## Your own example

*(The figure that belongs here draws a learner's pose beside the choreographer's, so it is left out of the public copy.)*

**Step 1. Measure from the hips.** The hip centre (halfway between points 11 and 12) becomes position (0, 0). Standing somewhere else in the frame no longer matters.

**Step 2. Use the torso as the ruler.** Every distance is divided by the dancer's own torso length (hip centre to shoulder centre). In your videos the torso is 220 pixels for you and between 271 and 489 pixels for the learners, depending on how close to the camera each one stood. After this step a hand "1.4 torso lengths above the hips" means the same for everyone.

**Step 3. Compare directions, not positions.** For each of 8 limb segments (upper arm, forearm, thigh, shin, left and right) the tool keeps only *where it points*. A long-armed and a short-armed dancer holding the same pose have hands in different places but arms pointing the same way. The tool also keeps 8 joint angles (how bent each elbow, shoulder, hip and knee is).

Two poses are then compared by asking, limb by limb, "how many degrees apart do these point?" In frame 100 your left forearm points along (−0.90, −0.44): mostly to the picture's left, and up. That is 64° away from straight up.

**Also done here.** The positions are smoothed over 7 frames so that single-frame wobble from the pose model does not look like movement, and a joint with confidence under 0.5 is filled in from the frames around it.

## What this cannot fix

A camera sees a flat picture. An arm pointing straight at the camera looks short, and its direction in the picture is unreliable. The tool notices a limb that looks much shorter than usual and trusts it less (`trust` in the code), but it cannot know where the arm really is. This is the "2D limit" of the whole project.

## Where it is in the code

All in the `Dancer` class in [dancefb/compare.py](../../dancefb/compare.py):

- `self.P`: positions from the hips, in torso lengths
- `self.limb_dir`: where each of the 8 limbs points, in every frame
- `self.angle`: how bent each of the 8 joints is
- `self.trust`: how much to believe each limb in each frame

## Try it

```powershell
.venv\Scripts\python.exe docs\lessons\try\lesson02.py
```

[The script](try/lesson02.py) does steps 1 to 3 by hand for one frame and prints the tool's own values next to yours. They match to within the smoothing.

## Check yourself

1. One learner's torso is 489 pixels in the frame and yours is 220. If both of you hold a hand one arm's length above the shoulder, whose wrist has the larger pixel distance from the hips? Whose is larger in torso lengths?
2. Why compare where the forearm *points* and not where the wrist *is*?
3. A learner faces the camera and punches straight towards it. What will the tool see?

<details><summary>Answers</summary>

1. The learner's in pixels. In torso lengths they are about the same, which is the point.
2. Wrist position depends on arm length. Direction does not.
3. An arm that suddenly looks very short. The tool lowers its trust in that arm. It cannot tell a punch forward from a bent elbow. That needs depth, which a single phone does not give.

</details>

## Python in this lesson

- **Arithmetic on arrays.** `(xy[11] + xy[12]) / 2` adds two points and halves the result, x and y at once.
- **Length of a line.** `np.linalg.norm(v)` is the length of the arrow `v`.
- **A direction.** Dividing an arrow by its own length gives an arrow of length 1 that keeps only the direction.
- **Angle between two directions.** `a @ b` multiplies them together (the "dot product"). For two length-1 arrows that gives the cosine of the angle between them, and `np.arccos` turns it back into an angle.
