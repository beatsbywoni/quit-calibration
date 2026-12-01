# Termination inference vs Lichess API status

requested 4000, returned 4000

| inferred | api status | n | consistent |
|---|---|---|---|
| draw | draw | 637 | yes |
| draw | outoftime | 190 | yes |
| draw | stalemate | 170 | yes |
| draw | timeout | 3 | yes |
| mate | mate | 1000 | yes |
| resign | resign | 1000 | yes |
| time | outoftime | 927 | yes |
| time | timeout | 73 | yes |

precision of inferred "resign": 1000/1000 = 1.0000

precision of inferred "mate": 1000/1000 = 1.0000

precision of inferred "time": 1000/1000 = 1.0000
