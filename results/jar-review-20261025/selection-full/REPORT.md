# JAR selection controls

Fixed decoder, original 40% budget, unchanged quality thresholds. All root choices are sealed before replay. Repeat seeds are not independent source records.

| Dataset | Selector | NMAE | Initial selected difficulty | Direct | Remaining |
|---|---|---:|---:|---:|---:|
| har | layout | 0.22780777 | 0.25446262 | 0.20896043 | 0.18931180 |
| har | quota_random | 0.22925631 | 0.24505604 | 0.19919460 | 0.19762910 |
| har | random | 0.24094898 | 0.24181528 | 0.20014452 | 0.18498650 |
| metro_traffic | layout | 0.08076213 | 0.23899244 | 0.20500430 | 0.24426917 |
| metro_traffic | quota_random | 0.10912744 | 0.21464673 | 0.15996407 | 0.26094408 |
| metro_traffic | random | 0.11009335 | 0.21094234 | 0.12362385 | 0.29631840 |
| movement_rss | layout | 0.29828771 | 0.23616997 | 0.20279322 | 0.21826028 |
| movement_rss | quota_random | 0.26304184 | 0.28351978 | 0.20707701 | 0.24922235 |
| movement_rss | random | 0.25725620 | 0.28088514 | 0.19261476 | 0.26947024 |
| occupancy_detection | layout | 0.02323349 | 0.32383035 | 0.11301589 | 0.62484600 |
| occupancy_detection | quota_random | 0.02624728 | 0.30185105 | 0.09800243 | 0.63684567 |
| occupancy_detection | random | 0.02599514 | 0.30563987 | 0.09074311 | 0.64435713 |
| room_occupancy | layout | 0.03806682 | 0.21828292 | 0.12769806 | 0.39719717 |
| room_occupancy | quota_random | 0.04533251 | 0.23061416 | 0.13030606 | 0.38732349 |
| room_occupancy | random | 0.03771003 | 0.23041538 | 0.08859035 | 0.43666168 |
| seoul_bike | layout | 0.13594055 | 0.30499808 | 0.22248367 | 0.37303374 |
| seoul_bike | quota_random | 0.14937458 | 0.29691769 | 0.21438580 | 0.36769757 |
| seoul_bike | random | 0.14680685 | 0.29467869 | 0.15996136 | 0.42468975 |
| tetouan_power | layout | 0.06662781 | 0.20186746 | 0.16380191 | 0.28488142 |
| tetouan_power | quota_random | 0.07816215 | 0.20673273 | 0.17551706 | 0.26163193 |
| tetouan_power | random | 0.07524683 | 0.20620545 | 0.10372613 | 0.33633818 |

replay_records.csv reports each sealed action, its identical starting state hash, exact paid count/cost, action count/cost and direct/remaining gains. Average local random probes within a state before averaging selection/adaptation repeats within a record. The final quota control removes both residual ranking and inhibition within tiles; it does not isolate the residual score from geometric spacing. Initial selected difficulty is order-independent; cumulative direct/remaining accounting depends on order and is not a causal attribution proof.
