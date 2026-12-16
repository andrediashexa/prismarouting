"""
Two `show runtime` readings five seconds apart, taken on the first production
box (VPP 26.06, 7 workers, 6 h 36 min of uptime, about 66,000 packets a second
in all) on 2026-12-16, rows trimmed to the polling nodes and the active nodes
that had run more than 100,000 times. Used by test_busy_window.py (#664).
"""

BEFORE = """Thread 0 vpp_main (lcore 0)
Time 23841.9, 10.000000 sec internal node vector rate 0.00 loops/sec 372481.93
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
---------------
Thread 1 vpp_wk_0 (lcore 1)
Time 23841.9, 10.000000 sec internal node vector rate 1.41 loops/sec 1703216.03
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active            6886412         8289224               0          2.16e3            1.20
bpa-in2out-handoff               active            9907322        11530959               0          1.00e3            1.16
bpa-out2in-handoff               active           13884121        17944686               0          1.02e3            1.29
bpa-out2in                       active           16572803        24601520               0          1.60e3            1.48
dpdk-input                       polling       50138865214        29513221               0          6.38e5            0.00
ens16-output                     active           23301076        32829754               0          8.65e2            1.41
ens16-tx                         active           23301076        32829754               0          9.16e2            1.41
ethernet-input                   active           23752226        29513221               0          1.51e3            1.24
ip4-input                        active           23752224        29513219               0          7.57e2            1.24
ip4-lookup                       active           23301118        32829796               0          5.81e2            1.41
ip4-rewrite                      active           23301097        32829775               0          5.11e2            1.41
ip4-sv-reassembly-feature        active           23752224        29513219               0          6.51e2            1.24
tap-input                        polling       50076078426               0               0          2.12e2            0.00
---------------
Thread 2 vpp_wk_1 (lcore 2)
Time 23841.9, 10.000000 sec internal node vector rate 1.23 loops/sec 1590759.81
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active            6903170         8796953               0          2.03e3            1.27
bpa-in2out-handoff               active           11317373        12723003               0          9.78e2            1.12
bpa-out2in-handoff               active           15621865        20662959               0          9.83e2            1.32
bpa-out2in                       active           11715023        17688841               0          1.64e3            1.51
dpdk-input                       polling       50245969160        33390108               0          5.70e5            0.00
ens16-output                     active           18488462        26428597               0          8.30e2            1.43
ens16-tx                         active           18488462        26428597               0          9.15e2            1.43
ethernet-input                   active           26858157        33390108               0          1.51e3            1.24
ip4-input                        active           26854040        33385979               0          8.44e2            1.24
ip4-lookup                       active           18488481        26428619               0          5.83e2            1.43
ip4-rewrite                      active           18488481        26428619               0          5.52e2            1.43
ip4-sv-reassembly-feature        active           26854040        33385979               0          6.70e2            1.24
tap-input                        polling       50183187073               0               0          2.13e2            0.00
---------------
Thread 3 vpp_wk_2 (lcore 3)
Time 23841.9, 10.000000 sec internal node vector rate 1.52 loops/sec 988333.94
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active           16995911        19397573               0          2.11e3            1.14
bpa-in2out-handoff               active            7684549         9155721               0          9.68e2            1.19
bpa-out2in-handoff               active           13337571        18471990               0          9.57e2            1.38
bpa-out2in                       active           18127065        27022708               0          1.73e3            1.49
dpdk-input                       polling       48209248990        27638410               0          6.60e5            0.00
ens16-output                     active           34873108        46336323               0          8.09e2            1.33
ens16-tx                         active           34873108        46336323               0          9.02e2            1.33
ethernet-input                   active           20977709        27638410               0          1.39e3            1.32
ip4-input                        active           20967055        27627713               0          8.51e2            1.32
ip4-lookup                       active           34873161        46336377               0          6.78e2            1.33
ip4-rewrite                      active           34873134        46336350               0          5.68e2            1.33
ip4-sv-reassembly-feature        active           20967055        27627713               0          6.00e2            1.32
tap-input                        polling       48146426998               0               0          2.18e2            0.00
---------------
Thread 4 vpp_wk_3 (lcore 4)
Time 23841.9, 10.000000 sec internal node vector rate 1.49 loops/sec 742441.25
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active            6966448         8785054               0          2.06e3            1.26
bpa-in2out-handoff               active           10434647        11815229               0          1.03e3            1.13
bpa-out2in-handoff               active           14716370        19751697               0          1.00e3            1.34
bpa-out2in                       active           13209592        20873708               0          1.59e3            1.58
dpdk-input                       polling       50370122349        31618015               0          5.92e5            0.00
ens16-output                     active           20012332        29603282               0          8.28e2            1.48
ens16-tx                         active           20012332        29603282               0          9.10e2            1.48
ethernet-input                   active           25121875        31618024               0          1.55e3            1.26
ip4-input                        active           25121863        31618012               0          8.24e2            1.26
ip4-lookup                       active           20012323        29603273               0          6.03e2            1.48
ip4-rewrite                      active           20012323        29603273               0          5.34e2            1.48
ip4-sv-reassembly-feature        active           25121863        31618012               0          7.13e2            1.26
tap-input                        polling       50307320345               9               0         1.19e12            0.00
---------------
Thread 5 vpp_wk_4 (lcore 5)
Time 23841.9, 10.000000 sec internal node vector rate 1.31 loops/sec 1507931.08
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active            9199640        10696509               0          2.28e3            1.16
bpa-in2out-handoff               active           10155802        11562236               0          1.10e3            1.14
bpa-out2in-handoff               active           14644530        20082428               0          1.03e3            1.37
bpa-out2in                       active           11583021        16086841               0          1.89e3            1.39
dpdk-input                       polling       49415446981        31651509               0          5.84e5            0.00
ens16-output                     active           20627111        26709292               0          1.03e3            1.29
ens16-tx                         active           20627111        26709292               0          1.02e3            1.29
ethernet-input                   active           24726455        31651509               0          1.56e3            1.28
ip4-input                        active           24719650        31644681               0          8.60e2            1.28
ip4-lookup                       active           20627117        26709299               0          8.16e2            1.29
ip4-rewrite                      active           20627114        26709296               0          6.36e2            1.29
ip4-sv-reassembly-feature        active           24719650        31644681               0          6.96e2            1.28
tap-input                        polling       49352951777               0               0          2.14e2            0.00
---------------
Thread 6 vpp_wk_5 (lcore 6)
Time 23841.9, 10.000000 sec internal node vector rate 1.28 loops/sec 1739163.15
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active           11335592        13219745               0          2.11e3            1.17
bpa-in2out-handoff               active            7907464         9278533               0          1.01e3            1.17
bpa-out2in-handoff               active           18004336        24543301               0          9.94e2            1.36
bpa-out2in                       active           16239980        25340518               0          1.61e3            1.56
dpdk-input                       polling       49892784683        33822232               0          5.52e5            0.00
ens16-output                     active           27313481        38502319               0          8.70e2            1.41
ens16-tx                         active           27313481        38502319               0          9.49e2            1.41
ethernet-input                   active           25838290        33822239               0          1.46e3            1.31
ip4-input                        active           25837890        33821835               0          7.84e2            1.31
ip4-lookup                       active           27313503        38502341               0          6.71e2            1.41
ip4-rewrite                      active           27313489        38502327               0          5.72e2            1.41
ip4-sv-reassembly-feature        active           25837890        33821835               0          6.84e2            1.31
tap-input                        polling       49829968322               7               0         1.54e12            0.00
---------------
Thread 7 vpp_wk_6 (lcore 7)
Time 23841.9, 10.000000 sec internal node vector rate 1.27 loops/sec 1574170.48
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active            6216469         7412164               0          2.42e3            1.19
bpa-in2out-handoff               active            9111968        10531639               0          1.08e3            1.16
bpa-out2in-handoff               active           19975185        24413883               0          9.43e2            1.22
bpa-out2in                       active           10591420        14256318               0          1.84e3            1.35
dpdk-input                       polling       78003228670        34963396               0          5.17e5            0.00
ens16-output                     active           16677513        21606609               0          9.01e2            1.30
ens16-tx                         active           16677513        21606609               0          9.92e2            1.30
ethernet-input                   active           29029615        34963396               0          1.57e3            1.20
ip4-input                        active           29011807        34945522               0          7.10e2            1.20
ip4-lookup                       active           16677596        21606702               0          6.86e2            1.30
ip4-rewrite                      active           16677514        21606611               0          6.25e2            1.30
ip4-sv-reassembly-feature        active           29011807        34945522               0          5.88e2            1.20
tap-input                        polling       77913840107               0               0          1.41e2            0.00
"""

AFTER = """Thread 0 vpp_main (lcore 0)
Time 23847.0, 10.000000 sec internal node vector rate 0.00 loops/sec 385590.97
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
---------------
Thread 1 vpp_wk_0 (lcore 1)
Time 23847.0, 10.000000 sec internal node vector rate 1.34 loops/sec 1463756.86
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active            6891486         8295859               0          2.16e3            1.20
bpa-in2out-handoff               active            9915134        11540890               0          1.00e3            1.16
bpa-out2in-handoff               active           13895875        17960349               0          1.02e3            1.29
bpa-out2in                       active           16586470        24621769               0          1.60e3            1.48
dpdk-input                       polling       50147380057        29538843               0          6.38e5            0.00
ens16-output                     active           23319684        32856601               0          8.65e2            1.41
ens16-tx                         active           23319684        32856601               0          9.16e2            1.41
ethernet-input                   active           23771760        29538843               0          1.51e3            1.24
ip4-input                        active           23771758        29538841               0          7.57e2            1.24
ip4-lookup                       active           23319726        32856643               0          5.81e2            1.41
ip4-rewrite                      active           23319705        32856622               0          5.11e2            1.41
ip4-sv-reassembly-feature        active           23771758        29538841               0          6.51e2            1.24
tap-input                        polling       50084593269               0               0          2.12e2            0.00
---------------
Thread 2 vpp_wk_1 (lcore 2)
Time 23847.0, 10.000000 sec internal node vector rate 1.18 loops/sec 1652685.64
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active            6910919         8805354               0          2.03e3            1.27
bpa-in2out-handoff               active           11356401        12764257               0          9.78e2            1.12
bpa-out2in-handoff               active           15645393        20691978               0          9.83e2            1.32
bpa-out2in                       active           11722669        17699834               0          1.64e3            1.51
dpdk-input                       polling       50253969067        33460381               0          5.69e5            0.00
ens16-output                     active           18503765        26447955               0          8.30e2            1.43
ens16-tx                         active           18503765        26447955               0          9.15e2            1.43
ethernet-input                   active           26920235        33460381               0          1.51e3            1.24
ip4-input                        active           26916118        33456252               0          8.44e2            1.24
ip4-lookup                       active           18503784        26447977               0          5.83e2            1.43
ip4-rewrite                      active           18503784        26447977               0          5.52e2            1.43
ip4-sv-reassembly-feature        active           26916118        33456252               0          6.70e2            1.24
tap-input                        polling       50191186980               0               0          2.13e2            0.00
---------------
Thread 3 vpp_wk_2 (lcore 3)
Time 23847.0, 10.000000 sec internal node vector rate 1.49 loops/sec 1276721.44
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active           17004394        19408190               0          2.11e3            1.14
bpa-in2out-handoff               active            7689841         9161693               0          9.68e2            1.19
bpa-out2in-handoff               active           13355564        18498121               0          9.57e2            1.39
bpa-out2in                       active           18140182        27042384               0          1.73e3            1.49
dpdk-input                       polling       48217110904        27670514               0          6.59e5            0.00
ens16-output                     active           34894545        46366594               0          8.09e2            1.33
ens16-tx                         active           34894545        46366594               0          9.02e2            1.33
ethernet-input                   active           21000928        27670514               0          1.39e3            1.32
ip4-input                        active           20990273        27659816               0          8.51e2            1.32
ip4-lookup                       active           34894598        46366648               0          6.78e2            1.33
ip4-rewrite                      active           34894571        46366621               0          5.68e2            1.33
ip4-sv-reassembly-feature        active           20990273        27659816               0          6.00e2            1.32
tap-input                        polling       48154288912               0               0          2.18e2            0.00
---------------
Thread 4 vpp_wk_3 (lcore 4)
Time 23847.0, 10.000000 sec internal node vector rate 1.39 loops/sec 1104543.36
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active            6978121         8802347               0          2.06e3            1.26
bpa-in2out-handoff               active           10444439        11827279               0          1.03e3            1.13
bpa-out2in-handoff               active           14736800        19780160               0          1.00e3            1.34
bpa-out2in                       active           13240456        20925881               0          1.59e3            1.58
dpdk-input                       polling       50376511617        31658776               0          5.91e5            0.00
ens16-output                     active           20054469        29672724               0          8.28e2            1.48
ens16-tx                         active           20054469        29672724               0          9.09e2            1.48
ethernet-input                   active           25152167        31658785               0          1.55e3            1.26
ip4-input                        active           25152155        31658773               0          8.24e2            1.26
ip4-lookup                       active           20054460        29672715               0          6.02e2            1.48
ip4-rewrite                      active           20054460        29672715               0          5.34e2            1.48
ip4-sv-reassembly-feature        active           25152155        31658773               0          7.13e2            1.26
tap-input                        polling       50313709613               9               0         1.19e12            0.00
---------------
Thread 5 vpp_wk_4 (lcore 5)
Time 23847.0, 10.000000 sec internal node vector rate 1.25 loops/sec 867882.89
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active            9216291        10715339               0          2.28e3            1.16
bpa-in2out-handoff               active           10164186        11572838               0          1.10e3            1.14
bpa-out2in-handoff               active           14666615        20118622               0          1.03e3            1.37
bpa-out2in                       active           11594334        16102577               0          1.89e3            1.39
dpdk-input                       polling       49422691297        31698306               0          5.83e5            0.00
ens16-output                     active           20654880        26743828               0          1.03e3            1.29
ens16-tx                         active           20654880        26743828               0          1.02e3            1.29
ethernet-input                   active           24756803        31698306               0          1.56e3            1.28
ip4-input                        active           24749997        31691477               0          8.60e2            1.28
ip4-lookup                       active           20654886        26743835               0          8.16e2            1.29
ip4-rewrite                      active           20654883        26743832               0          6.36e2            1.29
ip4-sv-reassembly-feature        active           24749997        31691477               0          6.96e2            1.28
tap-input                        polling       49360196093               0               0          2.14e2            0.00
---------------
Thread 6 vpp_wk_5 (lcore 6)
Time 23847.0, 10.000000 sec internal node vector rate 1.19 loops/sec 1165883.91
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active           11364034        13249733               0          2.11e3            1.17
bpa-in2out-handoff               active            7915639         9289084               0          1.01e3            1.17
bpa-out2in-handoff               active           18012953        24554262               0          9.95e2            1.36
bpa-out2in                       active           16258636        25364365               0          1.61e3            1.56
dpdk-input                       polling       49899415357        33843744               0          5.51e5            0.00
ens16-output                     active           27360216        38556099               0          8.70e2            1.41
ens16-tx                         active           27360216        38556099               0          9.49e2            1.41
ethernet-input                   active           25855034        33843751               0          1.46e3            1.31
ip4-input                        active           25854634        33843347               0          7.84e2            1.31
ip4-lookup                       active           27360238        38556121               0          6.72e2            1.41
ip4-rewrite                      active           27360224        38556107               0          5.72e2            1.41
ip4-sv-reassembly-feature        active           25854634        33843347               0          6.84e2            1.31
tap-input                        polling       49836598996               7               0         1.54e12            0.00
---------------
Thread 7 vpp_wk_6 (lcore 7)
Time 23847.0, 10.000000 sec internal node vector rate 1.23 loops/sec 2120293.27
             Name                 State         Calls          Vectors        Suspends      Packet-Clocks   Vectors/Call
bpa-in2out                       active            6224586         7422774               0          2.42e3            1.19
bpa-in2out-handoff               active            9121712        10543653               0          1.08e3            1.16
bpa-out2in-handoff               active           19993027        24434844               0          9.43e2            1.22
bpa-out2in                       active           10607971        14281036               0          1.84e3            1.35
dpdk-input                       polling       78017221938        34996375               0          5.17e5            0.00
ens16-output                     active           16702053        21641906               0          9.01e2            1.30
ens16-tx                         active           16702053        21641906               0          9.92e2            1.30
ethernet-input                   active           29057127        34996375               0          1.57e3            1.20
ip4-input                        active           29039315        34978497               0          7.10e2            1.20
ip4-lookup                       active           16702136        21641999               0          6.86e2            1.30
ip4-rewrite                      active           16702054        21641908               0          6.25e2            1.30
ip4-sv-reassembly-feature        active           29039315        34978497               0          5.88e2            1.20
tap-input                        polling       77927833375               0               0          1.41e2            0.00
"""
