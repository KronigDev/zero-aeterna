//! Districts that are full of buildings, and the ground below buildings.
use super::super::common::*;

/// A building of the city.
pub struct Building {
    pub template: Name,
    pub class: TileClass,
    pub constraint: Constraint,
}

/// Painter that fills an area with buildings, which look into the direction of the angle or to one of its other sides.
pub struct District<'a> {
    pub buildings: &'a [Building],
    pub angle: f64,
}

impl Painter for District<'_> {
    fn paint(&self, map: &RandomMap, area: &Area) {
        let taken = map.new_class();
        let sizes: Vec<Vec2> = self
            .buildings
            .iter()
            .map(|building| map.object_size(building.template, 0))
            .collect();
        let side = map.side();
        let mut seen = vec![false; side * side];
        let (sin, cos) = (libm::sin(self.angle), libm::cos(self.angle));
        let order: Vec<usize> = (0..self.buildings.len()).collect();
        for step in 0..4 * side * side {
            let from_center = vec2(step / (2 * side), step % (2 * side)) * 0.5 - map.center();
            let turned = vec2(from_center.x * cos + from_center.y * sin, from_center.y * cos - from_center.x * sin);
            let place = (turned + map.center()).round();
            if !area.contains(place)
                || std::mem::replace(&mut seen[place.x as usize * side + place.y as usize], true)
                || !map.is_passable(place)
            {
                continue;
            }
            for i in map.random.shuffled(&order) {
                let building = &self.buildings[i];
                if !building.constraint.allows(map, place) {
                    continue;
                }
                let angle = self.angle + map.random.whole(0, 3) * PI / 2.0;
                let size = sizes[i];
                let corners = [vec2(0, 0), vec2(size.x, 0), vec2(0, size.y), size].map(|corner| place + corner.rotate(angle));
                let free = in_areas(std::slice::from_ref(area)) & avoid![taken, 0] & Constraint::Passable;
                if let Some(tiles) = polygon(&corners, 0).place(map, &free) {
                    map.place(building.template, 0, Vec2::average(&corners), -angle);
                    (mark(building.class), mark(taken)).paint(map, &Area::new(tiles));
                    break;
                }
            }
        }
    }
}

/// Placer of the ground below objects.
pub struct GroundOf<'a>(pub &'a [Object]);

impl Placer for GroundOf<'_> {
    fn place(&self, map: &RandomMap, constraint: &Constraint) -> Option<Vec<Vec2>> {
        let below = |object: &Object| {
            let half = map.object_size(object.template, 0) / 2.0;
            let corners = [vec2(-half.x, -half.y), vec2(-half.x, half.y), vec2(half.x, -half.y), half];
            let corners = corners.map(|corner| object.position + corner.rotate(-object.angle));
            polygon(&corners, f64::INFINITY).place(map, constraint).unwrap_or_default()
        };
        Some(self.0.iter().flat_map(below).collect())
    }
}
