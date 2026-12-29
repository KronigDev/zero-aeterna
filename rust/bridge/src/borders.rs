//! Lines on the ground: borders of the land of every player and the ways to rally points, as ribbons that a shader lays onto the landscape.
use godot::prelude::*;
use sim::territory::Territories;
use sim::world::GAIA;
use std::collections::HashMap;

/// Side of a tile of land in units of the world.
const TILE: f32 = 8.0;
/// How far the line lies inside of its land, so that those of neighbours run side by side.
const INSET: f32 = 0.55;
/// Two bits of a tile that count for the line around it.
const CONNECTED: u8 = 128;

#[derive(Default)]
pub struct Ribbons {
    points: Vec<Vector3>,
    /// Direction in which the shader widens the ribbon.
    normals: Vec<Vector3>,
    /// Length along the line and edge (0 or 1).
    uvs: Vec<Vector2>,
    /// Number of the player and whether the line blinks.
    marks: Vec<Vector2>,
    indices: Vec<i32>,
}

impl Ribbons {
    /// Add a line through points of the map (x to the east, y to the north).
    pub fn line(&mut self, way: &[Vector2], closed: bool, player: u8, blinks: bool) {
        let count = way.len();
        if count < 2 {
            return;
        }
        let first = self.points.len() as i32;
        let steps = if closed { count + 1 } else { count };
        let mut length = 0.0;
        for i in 0..steps {
            let at = way[i % count];
            let (before, after) = if closed {
                (way[(i + count - 1) % count], way[(i + 1) % count])
            } else {
                (way[i.saturating_sub(1)], way[(i + 1).min(count - 1)])
            };
            if i > 0 {
                length += at.distance_to(way[(i - 1) % count]);
            }
            let along = (after - before).try_normalized().unwrap_or(Vector2::RIGHT);
            for edge in [0.0, 1.0] {
                self.points.push(Vector3::new(at.x, 0.0, -at.y));
                self.normals.push(Vector3::new(along.y, 0.0, along.x));
                self.uvs.push(Vector2::new(length, edge));
                self.marks.push(Vector2::new(f32::from(player), if blinks { 1.0 } else { 0.0 }));
            }
            if i > 0 {
                let here = first + i as i32 * 2;
                self.indices.extend([here - 2, here - 1, here, here, here - 1, here + 1]);
            }
        }
    }

    pub fn is_empty(&self) -> bool {
        self.indices.is_empty()
    }

    pub fn dictionary(&self) -> VarDictionary {
        vdict! {
            "points" => &PackedVector3Array::from(self.points.as_slice()),
            "normals" => &PackedVector3Array::from(self.normals.as_slice()),
            "uvs" => &PackedVector2Array::from(self.uvs.as_slice()),
            "marks" => &PackedVector2Array::from(self.marks.as_slice()),
            "indices" => &PackedInt32Array::from(self.indices.as_slice()),
        }
    }
}

/// The borders of all players. Land without a connection to a center of its owner is marked, because it will be lost.
pub fn borders(land: &Territories) -> Ribbons {
    let mut made = Ribbons::default();
    for (state, way) in outlines(land.per_side, |i| land.owners[i] | if land.connected[i] { CONNECTED } else { 0 }) {
        made.line(&inset(&rounded(&way), INSET), true, state & !CONNECTED, state & CONNECTED == 0);
    }
    made
}

/// Closed outlines of all areas with the same state, their land on the left side.
fn outlines(side: i32, state: impl Fn(usize) -> u8) -> Vec<(u8, Vec<(i32, i32)>)> {
    let at = |x: i32, z: i32| if x < 0 || z < 0 || x >= side || z >= side { None } else { Some(state((z * side + x) as usize)) };
    // Edges by the corner where they begin: direction 0 east, 1 north, 2 west, 3 south.
    let mut edges: HashMap<(i32, i32), [Option<u8>; 4]> = HashMap::new();
    let mut order = Vec::new();
    for z in 0..side {
        for x in 0..side {
            let own = at(x, z).unwrap();
            if own & !CONNECTED == GAIA {
                continue;
            }
            for (direction, (dx, dz), start) in [(0, (0, -1), (x, z)), (1, (1, 0), (x + 1, z)), (2, (0, 1), (x + 1, z + 1)), (3, (-1, 0), (x, z + 1))] {
                if at(x + dx, z + dz) != Some(own) {
                    edges.entry(start).or_default()[direction] = Some(own);
                    order.push((start, direction));
                }
            }
        }
    }
    let mut found = Vec::new();
    for (start, direction) in order {
        let Some(own) = edges[&start][direction] else { continue };
        let (mut corner, mut direction) = (start, direction);
        let mut way = Vec::new();
        loop {
            edges.get_mut(&corner).unwrap()[direction] = None;
            way.push(corner);
            let (dx, dz) = [(1, 0), (0, 1), (-1, 0), (0, -1)][direction];
            corner = (corner.0 + dx, corner.1 + dz);
            // Where areas touch only at a corner, each keeps to itself: turn left first.
            let next = [1, 0, 3].into_iter().map(|turn| (direction + turn) % 4).find(|d| edges.get(&corner).is_some_and(|e| e[*d] == Some(own)));
            match next {
                Some(next) => direction = next,
                None => break,
            }
        }
        found.push((own, way));
    }
    found
}

/// Make a soft curve of the steps between the tiles.
fn rounded(way: &[(i32, i32)]) -> Vec<Vector2> {
    let count = way.len();
    let place = |i: usize| Vector2::new(way[i % count].0 as f32, way[i % count].1 as f32) * TILE;
    // The middles of the edges turn a staircase into a straight line.
    let mut points: Vec<Vector2> = (0..count).map(|i| (place(i) + place(i + 1)) / 2.0).collect();
    for _ in 0..3 {
        points = (0..count).map(|i| (points[(i + count - 1) % count] + points[i] * 2.0 + points[(i + 1) % count]) / 4.0).collect();
    }
    for _ in 0..2 {
        points = (0..points.len()).flat_map(|i| {
            let (a, b) = (points[i], points[(i + 1) % points.len()]);
            [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        }).collect();
    }
    points
}

/// Move a closed line to its left.
fn inset(points: &[Vector2], by: f32) -> Vec<Vector2> {
    let count = points.len();
    (0..count).map(|i| {
        let along = (points[(i + 1) % count] - points[(i + count - 1) % count]).try_normalized().unwrap_or(Vector2::RIGHT);
        points[i] + Vector2::new(-along.y, along.x) * by
    }).collect()
}

/// A way with corners, close enough points to follow the ground.
pub fn along_the_ground(corners: &[Vector2]) -> Vec<Vector2> {
    const STEP: f32 = 2.0;
    // Cut the corners a little, so that the ribbon does not fold.
    let mut soft = Vec::new();
    for (i, corner) in corners.iter().enumerate() {
        if i == 0 || i + 1 == corners.len() {
            soft.push(*corner);
        } else {
            for (other, share) in [(corners[i - 1], 1.0), (corners[i + 1], 1.0)] {
                let way = other - *corner;
                soft.push(*corner + way * (share * 2.0 / way.length().max(0.01)).min(0.4));
            }
        }
    }
    let mut points = Vec::new();
    for pair in soft.windows(2) {
        let steps = (pair[0].distance_to(pair[1]) / STEP).ceil().max(1.0) as usize;
        points.extend((0..steps).map(|i| pair[0].lerp(pair[1], i as f32 / steps as f32)));
    }
    points.extend(soft.last());
    points
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_area_gets_one_outline() {
        // Two areas that touch at a corner, one with a hole, and a third at the edge of the map.
        let map = [
            0, 0, 0, 0, 0, 0,
            0, 1, 1, 1, 0, 2,
            0, 1, 0, 1, 0, 2,
            0, 1, 1, 1, 0, 0,
            0, 0, 0, 0, 1, 0,
            0, 0, 0, 0, 0, 0,
        ];
        let mut found: Vec<(u8, usize)> = outlines(6, |i| map[i]).into_iter().map(|(s, w)| (s, w.len())).collect();
        found.sort();
        assert_eq!(found, [(1, 4), (1, 4), (1, 12), (2, 6)]);
    }
}
