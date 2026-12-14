# Data contracts

Shared formats between game-engine, arena and web. Change this file before changing any of them.

## Cards
Two-character strings: rank then suit.
- Ranks: `23456789TJQKA`
- Suits: `s h d c`
- Examples: `"As"`, `"Td"`, `"2c"`

## Bot
| field | type | notes |
|---|---|---|
| name | string | 1-30 chars, unique per owner |
| owner | string | username |
| sliders | object | all 8 keys required, each a float in [0, 1], default 0.5 |

Slider keys:
| key | 0 means | 1 means |
|---|---|---|
| tightness | plays almost any hand | plays only premium hands |
| aggression | checks and calls | bets and raises |
| bluff | never bluffs | bluffs often |
| bet_size | small bets | large bets |
| stubbornness | folds to pressure | rarely folds once in |
| tilt | unaffected by losses | plays looser after big losses |
| position | ignores seat | much looser in late position |
| adapt | ignores opponents | exploits opponent tendencies |

Example: [examples/bot.json](examples/bot.json)

## Game engine API

### GET /health
`200 {"status": "ok"}`

### GET /presets
`200 {"presets": [{name, description, sliders}, ...]}`

Ready-made bots the web app can offer as starting points or opponents. Sliders use the same 8 keys as a bot.

### POST /play
Plays `hands` hands of no-limit hold'em with one table of bots. Stacks reset to `starting_stack` every hand, so there are no side pots. Small blind is `big_blind / 2`. The button moves one seat each hand. The same request with the same seed always gives the same response.

Request:
| field | type | rules |
|---|---|---|
| bots | list of `{id, sliders}` | 2-6 bots, unique ids |
| hands | int | 1-10000 |
| seed | int | required |
| starting_stack | int | default 1000 |
| big_blind | int | even, default 20 |
| history_sample | int | 0 to `hands`, default 0; how many hand histories to return, starting from the first |

Response `200`:
| field | type | notes |
|---|---|---|
| seed | int | echoed back |
| hands_played | int | |
| results | list of `{bot_id, net_chips, hands_won, showdowns_won, biggest_pot, vpip, pfr}` | net_chips across all bots sums to 0; vpip and pfr are fractions of hands played (0-1) |
| histories | list of hand histories | first `history_sample` hands |

Invalid request: `400 {"error": "<message>"}`

Every error uses the same shape: unknown route `404`, wrong method `405`, unexpected failure `500 {"error": "internal error"}`.

Examples: [examples/play-request.json](examples/play-request.json), [examples/play-response.json](examples/play-response.json)

## Hand history
| field | type | notes |
|---|---|---|
| hand_no | int | 1-based |
| button | string | bot_id on the button |
| hole_cards | object | bot_id -> two cards |
| board | list | 0-5 cards, only streets that were dealt |
| actions | list | in order, see below |
| winners | list of `{bot_id, amount, hand}` | amount is chips taken from the pot; hand is the category name, or null if everyone else folded |

Action:
| field | type | notes |
|---|---|---|
| street | string | preflop, flop, turn, river |
| bot_id | string | |
| action | string | small_blind, big_blind, fold, check, call, bet, raise |
| amount | int | chips added by this action (0 for fold/check) |
| reason | string | short explanation from the bot's decision; empty for blinds |

Hand categories: high card, pair, two pair, three of a kind, straight, flush, full house, four of a kind, straight flush.
On a split pot, each winner gets an equal share and any odd chip goes to the first winner left of the button.

Example: [examples/hand-history.json](examples/hand-history.json)

## MongoDB
Database `poker_arena`.

| collection | fields |
|---|---|
| bots | `_id, name, owner, sliders, created_at` |
| tournaments | `_id, status, bot_ids, hands_per_match, seed, created_at, started_at, finished_at, error` |
| matches | `_id, tournament_id, bot_ids, seed, hands_played, results, created_at` |
| hands | `_id, match_id, hand_no, button, hole_cards, board, actions, winners` |
| ratings | `_id (bot_id), elo, matches_played, updated_at` |

- `tournaments` is the job queue. web inserts `status: "queued"`, the arena claims one with `find_one_and_update` to `running` and sets it to `done` or `failed` (with `error`).
- The arena plays a round robin: one `/play` call per pair of bots, with match seed = tournament seed + pair index.
- `results` in matches uses the `/play` result format. `hands` stores the returned histories.
- Elo starts at 1200, K = 32, updated after each match from the sign of net_chips.
- Ids in API calls are `str(ObjectId)`.