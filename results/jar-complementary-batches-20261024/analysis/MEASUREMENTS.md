# JAR complementary batch development comparison

R = Random, F = original Full-JAR, C = JAR with conditional-covariance batch construction.

Each cell averages selection seeds 0/1 within each of two development records, then averages records. Lower NMAE and rho are better.

| Dataset | Budget | R NMAE | F NMAE | C NMAE | C vs F | C vs R | R rho | F rho | C rho |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| har | 20% | 0.353986 | 0.368193 | 0.376361 | +2.22% | +6.32% | 9.559 | 7.93 | 8.845 |
| har | 40% | 0.242661 | 0.247343 | 0.238379 | -3.62% | -1.76% | 7.285 | 5.774 | 5.937 |
| metro_traffic | 20% | 0.181432 | 0.237691 | 0.518468 | +118.13% | +185.76% | 1.253e+04 | 2549 | 536.5 |
| metro_traffic | 40% | 0.116680 | 0.128864 | 0.227563 | +76.59% | +95.03% | 1.006e+04 | 1.521e+04 | 6.206 |
| movement_rss | 20% | 0.357830 | 0.343497 | 0.352322 | +2.57% | -1.54% | 3.116 | 2.501 | 2.496 |
| movement_rss | 40% | 0.259388 | 0.250952 | 0.244208 | -2.69% | -5.85% | 2.293 | 1.954 | 1.876 |
| occupancy_detection | 20% | 0.040448 | 0.054117 | 0.062701 | +15.86% | +55.02% | 6.708 | 8.87 | 8.357 |
| occupancy_detection | 40% | 0.026021 | 0.049970 | 0.030424 | -39.12% | +16.92% | 4.547 | 8.719 | 5.043 |
| room_occupancy | 20% | 0.081990 | 0.127282 | 0.139127 | +9.31% | +69.69% | 1.305e+05 | 1.31e+05 | 7.433e+04 |
| room_occupancy | 40% | 0.035344 | 0.132965 | 0.133323 | +0.27% | +277.21% | 4.185e+04 | 3717 | 1.813e+04 |
| seoul_bike | 20% | 0.205400 | 0.682363 | 0.233024 | -65.85% | +13.45% | 2.706 | 8.121 | 3.098 |
| seoul_bike | 40% | 0.138262 | 0.204145 | 0.148195 | -27.41% | +7.18% | 1.923 | 2.722 | 1.991 |
| tetouan_power | 20% | 0.129800 | 0.501819 | 0.438429 | -12.63% | +237.77% | 10.87 | 63.54 | 47.48 |
| tetouan_power | 40% | 0.084080 | 0.150922 | 0.120242 | -20.33% | +43.01% | 7.303 | 15.12 | 11.16 |

## Matched-state gains relative to the four-random-batch mean

All rows below compare C with random actions from the identical pre-action state. Positive direct/remaining advantage improves NMAE; negative delta NMAE is better. Source strata are kept separate.

| Dataset | Source | Target fraction | C minus random NMAE | Direct advantage | Remaining advantage |
|---|---|---:|---:|---:|---:|
| har | initial | 0% | +0.046986 | -0.004078 | -0.042907 |
| har | jar_full | 20% | +0.006989 | +0.010962 | -0.017951 |
| har | random | 20% | -0.006618 | +0.005848 | +0.000770 |
| metro_traffic | initial | 0% | +0.135037 | -0.046651 | -0.088386 |
| metro_traffic | jar_full | 20% | +0.021361 | +0.003808 | -0.025169 |
| metro_traffic | random | 20% | +0.008025 | +0.013079 | -0.021104 |
| movement_rss | initial | 0% | -0.017588 | +0.010386 | +0.007203 |
| movement_rss | jar_full | 20% | +0.006034 | -0.006838 | +0.000804 |
| movement_rss | random | 20% | +0.002132 | +0.000686 | -0.002817 |
| occupancy_detection | initial | 0% | +0.002678 | -0.004444 | +0.001767 |
| occupancy_detection | jar_full | 20% | +0.081269 | -0.016441 | -0.064828 |
| occupancy_detection | random | 20% | +0.009412 | +0.003131 | -0.012543 |
| room_occupancy | initial | 0% | +0.048808 | -0.032180 | -0.016628 |
| room_occupancy | jar_full | 20% | +0.039772 | -0.003874 | -0.035898 |
| room_occupancy | random | 20% | -0.000529 | +0.005669 | -0.005140 |
| seoul_bike | initial | 0% | +0.128773 | -0.000712 | -0.128061 |
| seoul_bike | jar_full | 20% | +0.210294 | -0.009081 | -0.201213 |
| seoul_bike | random | 20% | +0.038548 | +0.000471 | -0.039019 |
| tetouan_power | initial | 0% | +0.332503 | -0.033290 | -0.299213 |
| tetouan_power | jar_full | 20% | +0.320810 | -0.007365 | -0.313445 |
| tetouan_power | random | 20% | +0.040928 | +0.007298 | -0.048226 |

These are local development observations with one frozen trained model per dataset; they do not establish final test or SOTA superiority.
