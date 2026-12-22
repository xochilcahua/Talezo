# Conlang Validation Battery Summary

## 1. By Prompt Mode (room_10db, Whisper large-v3-turbo)
| Mode | n | Word | Root | Role | Source | Particle | Exact | NP-Agree |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| context_primed | 5904 | 0.897 | 0.946 | 0.965 | 0.967 | 0.972 | 0.798 | 0.994 |
| hyphenated | 5904 | 0.514 | 0.623 | 0.801 | 0.599 | 0.670 | 0.200 | 0.911 |
| joined | 5904 | 0.509 | 0.624 | 0.767 | 0.604 | 0.679 | 0.199 | 0.865 |

## 2. Doubled vs Single Negation (T8)
| Mode | Variant | Word | Neg-Recovered | Exact |
|---|---|---:|---:|---:|
| context_primed | T8_negation | 0.885 | 0.992 | 0.756 |
| context_primed | T8_negation_single | 0.915 | 0.982 | 0.835 |
| hyphenated | T8_negation | 0.457 | 0.658 | 0.100 |
| hyphenated | T8_negation_single | 0.448 | 0.561 | 0.113 |
| joined | T8_negation | 0.477 | 0.742 | 0.115 |
| joined | T8_negation_single | 0.481 | 0.617 | 0.147 |

## 3. Speaking Rate & Rhythm
Voiced rate: **6.45 syll/s** (total 4.86) | %V: **58.5%** | delta-C: **14.0 ms** | nPVI-V: **36.7** | beat: **2.84** (4.3 Hz)

## 4. Simulated LLM Receiver (condition c, 4-bit)
n=100 | Exact gloss: **0.040** | Tok: **0.283** | Root: 0.500 | Role: 0.762 | Source: 0.037 | Particle: 0.494
