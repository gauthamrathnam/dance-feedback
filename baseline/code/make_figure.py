"""Figure 1: reference moves (top) and the learner's matched moves (bottom).
Boxes show position (right / wrong); lines show timing (on time / late or early).
The learner is placed on the song's clock with her constant lag removed."""
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch
from matplotlib.lines import Line2D

import sys
r = json.load(open(sys.argv[1]))
off = r['offset']
GREEN, YELLOW, RED, BLUE = '#2b8a3e', '#dd9a00', '#d6246e', '#4c6ef5'

fig, ax = plt.subplots(figsize=(6.5, 2.6), dpi=300)
g = 0.012
summary = []
for k, row in enumerate(r['rows']):
    rs, ls = row.get('ref_span'), row.get('learner_span')
    wrong = row['label'] == 'wrong'                       # position
    off_time = row.get('timing_s') is not None            # timing (late or early)
    box = RED if wrong else GREEN
    line = YELLOW if off_time else GREEN
    summary.append((row.get('ref'), row['label'], row.get('timing'), row.get('timing_s'), 'red' if wrong else 'green', 'yellow' if off_time else 'green'))
    if rs:
        a, b = rs
        if k == 0:
            a = row['ref_start']
        ax.add_patch(Rectangle((a + g, 1.75), b - a - 2 * g, 0.5, fc=BLUE, ec='black', lw=0.5))
        ax.text((a + b) / 2, 2.0, str(row['ref']), ha='center', va='center', color='white', fontsize=7)
    if ls:
        a, b = ls
        if k == 0:
            a = row['learner_start']
        a, b = a - off, b - off
        ax.add_patch(Rectangle((a + g, 0.75), b - a - 2 * g, 0.5, fc=box, ec='black', lw=0.5))
        ax.text((a + b) / 2, 1.0, str(row['ref']) if row.get('ref') else '+', ha='center', va='center', color='white', fontsize=7)
        if rs:
            ax.plot([rs[1], b], [1.75, 1.25], color=line, lw=1.2, solid_capstyle='round')
r1 = r['rows'][0]
ax.plot([r1['ref_start'], r1['learner_start'] - off], [1.75, 1.25], color=GREEN, lw=1.2, solid_capstyle='round')

ax.set_ylim(0.55, 2.45); ax.set_xlim(0.1, max(8.75, max(row['learner_span'][1] for row in r['rows'] if row.get('learner_span')) - off + 0.2))
ax.set_yticks([1, 2]); ax.set_yticklabels(['learner', 'reference'], fontsize=8)
ax.set_xticks(range(1, 9)); ax.tick_params(axis='x', labelsize=8)
ax.set_xlabel('time in the song clip (s)', fontsize=8)
for s in ['top', 'right']:
    ax.spines[s].set_visible(False)
handles = [Patch(fc=GREEN, ec='black', lw=0.5, label='right move'),
           Patch(fc=RED, ec='black', lw=0.5, label='wrong move'),
           Line2D([0], [0], color=GREEN, lw=1.6, label='on time'),
           Line2D([0], [0], color=YELLOW, lw=1.6, label='late or early')]
ax.legend(handles=handles, loc='lower center', bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False,
          fontsize=8, handlelength=1.6, columnspacing=1.6)
fig.tight_layout(rect=(0, 0.085, 1, 1))
fig.text(0.5, 0.035, sys.argv[3], ha='center', va='center', fontsize=8.5)
fig.savefig(sys.argv[2])
for s in summary:
    print(s)
