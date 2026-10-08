// Adjustable layout prototype, dimensions in millimetres. Not the imported CAD.
// Existing wheel dimensions are user-reported; motor/sensor hole patterns unknown.
// OpenSCAD: select part="base", "sensor_slide", "gauges", or "layout".
part = "layout";
base_length = 150;
base_width = 100;
plate_thickness = 3;
axle_x = 0;
base_rear_x = -80;
wheel_diameter = 67;
wheel_width = 20;
wheel_track = 130; // illustrative center-to-center spacing; MEASURE before final print
sensor_offset = 60; // adjustable study value; not yet a controller calibration
slot_width = 3.4; // M3 clearance trial, confirm printer fit
slot_length = 25;
$fn = 48;

assert(base_length > 100 && base_width > 60 && plate_thickness >= 2);
assert(wheel_track - wheel_width >= base_width + 2, "Wheel/body clearance is too small");
assert(wheel_track + wheel_width <= 220, "Outside wheel width exceeds envelope");
assert(base_length < 220 && sensor_offset + 12 - base_rear_x <= 220);

module slot(length=slot_length, width=slot_width, height=plate_thickness+2) {
    hull() {
        translate([-length/2+width/2,0,0]) cylinder(h=height,d=width);
        translate([length/2-width/2,0,0]) cylinder(h=height,d=width);
    }
}
module base() {
    difference() {
        translate([base_rear_x,-base_width/2,0]) cube([base_length,base_width,plate_thickness]);
        // Universal slotted rails for clamps/straps; no assumed TT mounting holes.
        for(x=[-55,-20,20,50]) for(y=[-35,0,35])
            translate([x,y,-1]) slot();
        // Rear caster mounting trial slots. Verify support geometry on the rolling rig.
        for(y=[-15,15]) translate([-65,y,-1]) slot(15);
    }
}
module sensor_slide() {
    difference() {
        cube([18,60,plate_thickness]);
        for(y=[15,45]) translate([9,y,-1]) rotate([0,0,90]) slot(22);
    }
    // Strap the actual board to this carrier after measuring its footprint.
}
module gauges() {
    // Place alongside optical emitters as height references; never under live motors.
    for(i=[0:4]) translate([i*24,0,0]) cube([20,10,i+2]);
}
module layout() {
    color("lightgray") base();
    for(side=[-1,1])
        color("black") translate([axle_x,side*wheel_track/2,wheel_diameter/2])
            rotate([90,0,0]) cylinder(h=wheel_width,d=wheel_diameter,center=true);
    color("orange") translate([sensor_offset-9,-30,-10]) sensor_slide();
    // Translucent keepout, not a model of an unmeasured motor or battery.
    color([0,0.5,1,0.25]) translate([-25,-25,plate_thickness]) cube([50,50,25]);
}

if(part=="base") base();
else if(part=="sensor_slide") sensor_slide();
else if(part=="gauges") gauges();
else if(part=="layout") layout();
else assert(false,"Unknown part");
