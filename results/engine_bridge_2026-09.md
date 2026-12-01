# Local engine vs Lichess server evaluation on the same positions (bridge sample)

positions: 9,883

| speed | n | both centipawn | median local | median server | slope server~local (through origin) | local mate / server mate | mate in both |
|---|---|---|---|---|---|---|---|
| bullet | 999 | 669 | -669 | -794 | 1.227 | 0.314 / 0.291 | 0.275 |
| blitz | 4,799 | 3,365 | -638 | -780 | 1.191 | 0.274 / 0.274 | 0.249 |
| rapid | 3,840 | 2,671 | -651 | -791 | 1.213 | 0.277 / 0.282 | 0.254 |
| classical | 245 | 171 | -640 | -811 | 1.271 | 0.269 / 0.273 | 0.241 |
| all | 9,883 | 6,876 | -645 | -785 | 1.206 | 0.279 / 0.279 | 0.254 |
