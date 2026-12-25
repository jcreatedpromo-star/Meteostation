use <meteo_case_v2.scad>
which = "lid";
W = 118.8; D = 44.5; lid_t = 2.4; mq_dome_h = 12;
// X(25) = 2.4+7+25, Y(124) = 2.4+1+124
if (which == "base") base();
if (which == "lid") translate([W, 0, D + lid_t]) rotate([0, 180, 0]) lid();
if (which == "dome") translate([34.4, 127.4, D + lid_t + mq_dome_h]) rotate([180, 0, 0]) dome();
