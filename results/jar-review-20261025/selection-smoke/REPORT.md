# JAR selection controls

Fixed decoder, original 40% budget, unchanged quality thresholds. All root choices are sealed before replay. Repeat seeds are not independent source records.

| Dataset | Selector | NMAE | Initial selected difficulty | Direct | Remaining |
|---|---|---:|---:|---:|---:|
| har | layout | 0.43929350 | 0.39398325 | 0.37261581 | 0.14708094 |
| har | quota_random | 0.43747838 | 0.37073222 | 0.35393658 | 0.16757529 |
| har | random | 0.47353610 | 0.36261819 | 0.32096862 | 0.16448553 |
| metro_traffic | layout | 0.09894508 | 0.28899929 | 0.26525186 | 0.34576794 |
| metro_traffic | quota_random | 0.12328795 | 0.28190952 | 0.23277253 | 0.35390439 |
| metro_traffic | random | 0.13600719 | 0.30105340 | 0.15091678 | 0.42304090 |
| movement_rss | layout | 0.35272132 | 0.21875200 | 0.17233257 | 0.17719093 |
| movement_rss | quota_random | 0.24229702 | 0.26284042 | 0.22532042 | 0.23462738 |
| movement_rss | random | 0.25363160 | 0.28034389 | 0.20163745 | 0.24697577 |
| occupancy_detection | layout | 0.01440900 | 0.09157046 | 0.03930700 | 0.13794786 |
| occupancy_detection | quota_random | 0.01213637 | 0.07837396 | 0.03353576 | 0.14599174 |
| occupancy_detection | random | 0.01444916 | 0.07276895 | 0.02871904 | 0.14849566 |
| room_occupancy | layout | 0.02067619 | 0.20336618 | 0.08189709 | 0.41614159 |
| room_occupancy | quota_random | 0.01958016 | 0.20142109 | 0.07611659 | 0.42301812 |
| room_occupancy | random | 0.01975176 | 0.20991678 | 0.06045537 | 0.43850774 |
| seoul_bike | layout | 0.12572973 | 0.29451322 | 0.19985696 | 0.39315464 |
| seoul_bike | quota_random | 0.13942685 | 0.28893066 | 0.18908193 | 0.39023256 |
| seoul_bike | random | 0.12966731 | 0.29794313 | 0.15328740 | 0.43578663 |
| tetouan_power | layout | 0.05818576 | 0.18268209 | 0.14718890 | 0.26270926 |
| tetouan_power | quota_random | 0.07912665 | 0.18820706 | 0.14143847 | 0.24751880 |
| tetouan_power | random | 0.06436570 | 0.19461308 | 0.10165880 | 0.30205942 |

replay_records.csv reports each sealed action, its identical starting state hash, exact paid count/cost, action count/cost and direct/remaining gains. Average local random probes within a state before averaging selection/adaptation repeats within a record. The final quota control removes both residual ranking and inhibition within tiles; it does not isolate the residual score from geometric spacing. Initial selected difficulty is order-independent; cumulative direct/remaining accounting depends on order and is not a causal attribution proof.
