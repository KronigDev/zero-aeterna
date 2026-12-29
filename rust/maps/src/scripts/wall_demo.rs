//! Wall Demo: A demonstration of wall placement methods/code in random maps.
use super::common::*;

/// Every row of the map shows one way to build walls, every column one kind of wall. Angles are the direction of the outer side,
/// zero is to the right. Walls grow to the left when seen from the inside.
pub fn generate(map: &RandomMap) {
    map.start(0, "grass1");
    map.progress(50);

    let border = 5.0;
    let gap = 10.0;
    let width = map.size() - 2.0 * border;
    let styles = map.all_walls();
    let column = width / styles.len() as f64;
    let mut row = border;
    let place = |i: usize, row: f64, radius: f64| vec2(border, row) + vec2(radius, radius) + vec2(i as f64 * column, 0);
    let mark_center = |place: Vec2, angle: f64| map.place("structures/obelisk", 0, place, angle);
    // As large as the column and the rest of the map allow
    let radius_for = |row: f64, share: f64| ((map.size() - row - gap) / share).min((column - gap) / 2.0);

    // Piece by piece, also with corners
    for (i, style) in styles.iter().enumerate() {
        let wall = [
            "start", "long", "tower", "tower", "tower", "medium", "outpost", "medium", "cornerOut", "medium", "cornerIn", "medium",
            "house", "end", "entryTower", "start", "short", "barracks", "gate", "tower", "medium", "fort", "medium", "end",
        ];
        let angle = PI / 16.0 * libm::sin(i as f64 * PI / 4.0);
        map.walls(style).wall(place(i, row, 0.0), &wall, angle);
    }
    row += 80.0 + gap;

    // Small fortresses with the gate in the direction of the angle
    let radius = 15.0;
    for (i, style) in styles.iter().enumerate() {
        let wall = ["gate", "tower", "short", "cornerIn", "short", "tower"].repeat(4);
        let angle = i as f64 * PI / 32.0;
        let center = place(i, row, radius);
        mark_center(center, angle);
        map.walls(style).fortress(center, &wall, angle);
    }
    row += 2.0 * radius + gap;

    // The walls that Iberians start with
    let radius = radius_for(row, 3.0);
    for (i, style) in styles.iter().enumerate() {
        let center = place(i, row, radius);
        mark_center(center, 0.0);
        map.walls(style).circuit(center, radius);
    }
    row += 2.0 * radius + gap;

    // Half, three quarters of and full circles
    let radius = radius_for(row, 3.0);
    for (i, style) in styles.iter().enumerate() {
        let angle = i as f64 * PI / 16.0;
        let center = place(i, row, radius);
        mark_center(center, angle);
        map.walls(style)
            .circle(center, radius, &["tower", "medium", "house"], angle, PI / 2.0 * (i % 3 + 2) as f64);
    }
    row += 2.0 * radius + gap;

    // Three to eight equal sides without the first one
    let radius = radius_for(row, 2.0);
    for (i, style) in styles.iter().enumerate() {
        let angle = i as f64 * PI / 16.0;
        let center = place(i, row, radius);
        mark_center(center, angle);
        map.walls(style).polygon(center, radius, &["medium", "tower"], angle, i % 6 + 3);
    }
    row += 2.0 * radius + gap;

    // The same with sides of different length
    let radius = radius_for(row, 2.0);
    for (i, style) in styles.iter().enumerate() {
        let angle = i as f64 * PI / 16.0;
        let center = place(i, row, radius);
        mark_center(center, angle);
        map.walls(style).irregular_polygon(center, radius, angle, i % 6 + 3, 0.5);
    }
    row += 2.0 * radius + gap;

    // Straight walls of growing length
    let longest = map.size() - row - border - gap;
    let count = (column / gap).floor();
    for (i, style) in styles.iter().enumerate() {
        for wall in times(count) {
            let start = vec2(border + (i as f64 * count + wall as f64) * column / count, row);
            let end = start + vec2(0, (wall as f64 + 1.0) * longest / count);
            map.walls(style).line(start, end, &["tower", "medium"], true);
        }
    }
}
