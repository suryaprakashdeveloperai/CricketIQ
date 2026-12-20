# CRICKET IQ – Scoring & Format Specifications

## Supported Leagues & Format Rules

| League Code | Overs / Balls | Balls per Over / Set | Max Balls per Bowler | Notes |
|---|---|---|---|---|
| `IPL` | 20 overs (120 balls) | 6 | 24 | Impact Player rule active since 2023 |
| `T20I` | 20 overs (120 balls) | 6 | 24 | Standard ICC T20I rules |
| `BBL` | 20 overs (120 balls) | 6 | 24 | Power Surge / BBL-specific rules supported |
| `PSL` | 20 overs (120 balls) | 6 | 24 | Standard T20 rules |
| `SA20` | 20 overs (120 balls) | 6 | 24 | Bonus point / standard T20 rules |
| `THE_HUNDRED` | 100 balls | 5 (5-ball sets) | 20 (max 20 balls; consecutive sets allowed) | 25-ball Powerplay |

## Default Fantasy Scoring Ruleset (`T20_GL_V1`)
- **Batting**: Run `+1`, Boundary (4) `+1`, Six `+2`, 30-Run Bonus `+4`, Half-Century `+8`, Century `+16`, Duck `-2` (non-bowlers)
- **Bowling**: Wicket `+25` (excl. Run Out), LBW/Bowled Bonus `+8`, 3-Wicket Haul `+4`, 4-Wicket Haul `+8`, 5-Wicket Haul `+16`, Maiden Over `+12`
- **Fielding**: Catch `+8`, 3-Catch Bonus `+4`, Stumping `+12`, Direct Run-Out `+12`, Indirect Run-Out `+6`
- **Multipliers**: Captain `2.0x`, Vice-Captain `1.5x`
- **Team Eligibility**: 11 players, max 7 from one team, credit cap `100.0`, WK `1–4`, BAT `1–6`, AR `1–6`, BOWL `1–6`
