# Termination inference vs Lichess API status

requested 4000, returned 4000

| inferred | api status | n | consistent |
|---|---|---|---|
| draw | draw | 651 | yes |
| draw | outoftime | 152 | yes |
| draw | stalemate | 193 | yes |
| draw | timeout | 4 | yes |
| mate | mate | 1000 | yes |
| resign | resign | 1000 | yes |
| time | outoftime | 938 | yes |
| time | timeout | 62 | yes |

precision of inferred "resign": 1000/1000 = 1.0000

precision of inferred "mate": 1000/1000 = 1.0000

precision of inferred "time": 1000/1000 = 1.0000
