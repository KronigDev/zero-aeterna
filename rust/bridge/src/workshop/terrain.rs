//! Brushes and other tools that shape and paint the ground of a map.
use data::map::{HEIGHT_STEPS, Map, TILE};

/// A brush over a place on the ground, in game units.
#[derive(Clone, Copy, Debug)]
pub struct Brush {
    pub x: f32,
    pub z: f32,
    pub radius: f32,
    pub square: bool,
}

/// Rows and columns that have changed, both ends included.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Area {
    pub low: [usize; 2],
    pub high: [usize; 2],
}

impl Area {
    pub fn join(self, other: Self) -> Self {
        let pick = |a: [usize; 2], b: [usize; 2], f: fn(usize, usize) -> usize| [f(a[0], b[0]), f(a[1], b[1])];
        Self { low: pick(self.low, other.low, usize::min), high: pick(self.high, other.high, usize::max) }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Shape {
    Raise,
    /// Like raising, but with a sharp ridge in the middle.
    Ridge,
    Smooth,
    Roughen,
    Flatten,
}

impl Brush {
    /// 0 in the middle, 1 at the edge, more outside.
    fn distance(&self, x: f32, z: f32) -> f32 {
        let (dx, dz) = ((x - self.x).abs(), (z - self.z).abs());
        (if self.square { dx.max(dz) } else { dx.hypot(dz) }) / self.radius.max(0.1)
    }

    /// Points whose place, shifted by `shift` tiles, may lie under the brush.
    fn area(&self, count: usize, shift: f32) -> Option<Area> {
        let side = TILE as f32;
        let end = count as f32 - 1.0;
        let range = |middle: f32| {
            let (low, high) = (((middle - self.radius) / side - shift).ceil(), ((middle + self.radius) / side - shift).floor());
            (high >= 0.0 && low <= end && low <= high).then(|| (low.max(0.0) as usize, high.min(end) as usize))
        };
        let ((left, right), (south, north)) = (range(self.x)?, range(self.z)?);
        Some(Area { low: [left, south], high: [right, north] })
    }
}

/// An even number between -1 and 1 for a place, always the same.
fn noise(x: usize, z: usize, salt: u32) -> f32 {
    let mut n = (x as u32).wrapping_mul(0x9e37_79b1) ^ (z as u32).wrapping_mul(0x85eb_ca77) ^ salt.wrapping_mul(0xc2b2_ae3d);
    n ^= n >> 15;
    n = n.wrapping_mul(0x2c1b_3c6d);
    n ^= n >> 12;
    n = n.wrapping_mul(0x297a_2d39);
    n ^= n >> 15;
    n as f32 / u32::MAX as f32 * 2.0 - 1.0
}

/// Change the height under the brush. `amount` is in game units for the middle of the brush; `rest` keeps what is smaller than a step.
/// `level` is the height to flatten to.
pub fn shape(map: &mut Map, rest: &mut Vec<f32>, brush: Brush, shape: Shape, amount: f32, level: f32, salt: u32) -> Option<Area> {
    let row = map.size + 1;
    let area = brush.area(row, 0.0)?;
    rest.resize(row * row, 0.0);
    let old = |map: &Map, x: usize, z: usize| f32::from(map.heights[z * row + x]);
    let mut changes = Vec::new();
    for z in area.low[1]..=area.high[1] {
        for x in area.low[0]..=area.high[0] {
            let distance = brush.distance((x as i32 * TILE) as f32, (z as i32 * TILE) as f32);
            if distance > 1.0 {
                continue;
            }
            let soft = (1.0 - distance * distance).powi(2);
            let now = old(map, x, z);
            let most = amount.abs() * HEIGHT_STEPS as f32;
            let change = match shape {
                Shape::Raise => amount * HEIGHT_STEPS as f32 * soft,
                Shape::Ridge => amount * HEIGHT_STEPS as f32 * (1.0 - distance),
                Shape::Smooth => {
                    let (mut sum, mut count) = (0.0, 0.0);
                    for dz in z.saturating_sub(2)..=(z + 2).min(map.size) {
                        for dx in x.saturating_sub(2)..=(x + 2).min(map.size) {
                            let weight = if dx == x && dz == z { 0.0 } else { 1.0 };
                            sum += old(map, dx, dz) * weight;
                            count += weight;
                        }
                    }
                    (sum / count - now).clamp(-most, most) * (0.3 + 0.7 * soft)
                }
                Shape::Roughen => most * noise(x, z, salt) * (0.3 + 0.7 * soft),
                Shape::Flatten => (level * HEIGHT_STEPS as f32 - now).clamp(-most, most),
            };
            changes.push((z * row + x, change));
        }
    }
    for (at, change) in changes {
        let wanted = f32::from(map.heights[at]) + rest[at] + change;
        let height = wanted.round().clamp(0.0, f32::from(u16::MAX));
        // Whoever lets go of the brush and begins again should not get something from before.
        rest[at] = (wanted - height).clamp(-0.5, 0.5);
        map.heights[at] = height as u16;
    }
    Some(area)
}

/// Number of a texture on this map; new ones are added.
pub fn number_of(map: &mut Map, texture: &str) -> Option<u16> {
    if let Some(at) = map.textures.iter().position(|t| t == texture) {
        return Some(at as u16);
    }
    // The display has room for this many.
    if map.textures.len() >= 256 {
        forget_unused(map);
    }
    if map.textures.len() >= 256 {
        return None;
    }
    map.textures.push(texture.to_owned());
    Some(map.textures.len() as u16 - 1)
}

/// Remove textures from the list that no tile has.
pub fn forget_unused(map: &mut Map) {
    let mut used = vec![false; map.textures.len()];
    map.tiles.iter().for_each(|t| used[usize::from(*t)] = true);
    let mut numbers = vec![0u16; used.len()];
    let mut kept = Vec::new();
    for (i, name) in map.textures.drain(..).enumerate() {
        if used[i] {
            numbers[i] = kept.len() as u16;
            kept.push(name);
        }
    }
    map.textures = kept;
    map.tiles.iter_mut().for_each(|t| *t = numbers[usize::from(*t)]);
}

/// Paint a texture. `above` decides whether it lies over its neighbours at the edges or under them.
pub fn paint(map: &mut Map, brush: Brush, texture: &str, above: bool) -> Option<Area> {
    let number = number_of(map, texture)?;
    let area = brush.area(map.size, 0.5)?;
    let size = map.size;
    let reach = |v: usize| v.saturating_sub(1)..=(v + 1).min(size - 1);
    let mut found = Vec::new();
    for z in area.low[1]..=area.high[1] {
        for x in area.low[0]..=area.high[0] {
            if brush.distance((x as f32 + 0.5) * TILE as f32, (z as f32 + 0.5) * TILE as f32) <= 1.0 {
                found.push((x, z));
            }
        }
    }
    let around = found.iter().flat_map(|&(x, z)| reach(z).flat_map(move |z| reach(x).map(move |x| z * size + x)));
    let others = around.filter(|at| map.tiles[*at] != number).map(|at| map.priorities[at]);
    let priority = if above { others.max().map_or(0, |p| p.saturating_add(1)) } else { others.min().map_or(0, |p| p.saturating_sub(1)) };
    for (x, z) in found {
        map.tiles[z * size + x] = number;
        map.priorities[z * size + x] = priority;
    }
    Some(area)
}

fn tile_at(map: &Map, x: f32, z: f32) -> Option<(usize, usize)> {
    let place = |v: f32| (v >= 0.0 && v < (map.size as i32 * TILE) as f32).then(|| (v / TILE as f32) as usize);
    Some((place(x)?, place(z)?))
}

pub fn texture_at(map: &Map, x: f32, z: f32) -> Option<&str> {
    let (x, z) = tile_at(map, x, z)?;
    map.textures.get(usize::from(map.tiles[z * map.size + x])).map(String::as_str)
}

fn everything(map: &Map) -> Area {
    Area { low: [0, 0], high: [map.size - 1, map.size - 1] }
}

/// Put a texture everywhere where the one under this place is.
pub fn replace(map: &mut Map, x: f32, z: f32, texture: &str) -> Option<Area> {
    let (x, z) = tile_at(map, x, z)?;
    let old = map.tiles[z * map.size + x];
    let number = number_of(map, texture)?;
    // Numbers may have moved while there was no room.
    let old = if map.tiles[z * map.size + x] == old { old } else { map.tiles[z * map.size + x] };
    map.tiles.iter_mut().filter(|t| **t == old).for_each(|t| *t = number);
    Some(everything(map))
}

/// The same, but only as far as the texture reaches without a gap.
pub fn fill(map: &mut Map, x: f32, z: f32, texture: &str) -> Option<Area> {
    let (x, z) = tile_at(map, x, z)?;
    let number = number_of(map, texture)?;
    let size = map.size;
    let old = map.tiles[z * size + x];
    if old == number {
        return None;
    }
    let mut open = vec![(x, z)];
    map.tiles[z * size + x] = number;
    while let Some((x, z)) = open.pop() {
        let next = [(x.wrapping_sub(1), z), (x + 1, z), (x, z.wrapping_sub(1)), (x, z + 1)];
        for (x, z) in next.into_iter().filter(|(x, z)| *x < size && *z < size) {
            let tile = &mut map.tiles[z * size + x];
            if *tile == old {
                *tile = number;
                open.push((x, z));
            }
        }
    }
    Some(everything(map))
}

/// A new size, with the old ground shifted by some tiles. What was at the edge goes on beyond it; objects outside are left out.
pub fn resize(map: &mut Map, size: usize, shift: [i32; 2]) {
    let from = |v: usize, shift: i32, end: usize| (v as i32 - shift).clamp(0, end as i32) as usize;
    let old = map.size;
    let mut heights = Vec::with_capacity((size + 1) * (size + 1));
    for z in 0..=size {
        for x in 0..=size {
            heights.push(map.heights[from(z, shift[1], old) * (old + 1) + from(x, shift[0], old)]);
        }
    }
    let (mut tiles, mut priorities) = (Vec::with_capacity(size * size), Vec::with_capacity(size * size));
    for z in 0..size {
        for x in 0..size {
            let at = from(z, shift[1], old - 1) * old + from(x, shift[0], old - 1);
            tiles.push(map.tiles[at]);
            priorities.push(map.priorities[at]);
        }
    }
    (map.size, map.heights, map.tiles, map.priorities) = (size, heights, tiles, priorities);
    let end = (size as i64 * i64::from(TILE)) << 16;
    let move_by = shift.map(|s| i64::from(s * TILE) << 16);
    map.objects.retain_mut(|o| {
        let (x, z) = (i64::from(o.x) + move_by[0], i64::from(o.z) + move_by[1]);
        let stays = (0..end).contains(&x) && (0..end).contains(&z);
        if stays {
            (o.x, o.z) = (x as i32, z as i32);
        }
        stays
    });
    let left: std::collections::HashSet<u32> = map.objects.iter().map(|o| o.id).collect();
    map.objects.iter_mut().for_each(|o| o.garrison.retain(|g| left.contains(g)));
}

/// Take the heights from a picture: `values` between 0 and 1, the first row in the north.
pub fn from_picture(map: &mut Map, values: &[f32], width: usize, height: usize, most: f32) {
    let value = |x: usize, y: usize| values[y.min(height - 1) * width + x.min(width - 1)];
    for z in 0..=map.size {
        for x in 0..=map.size {
            let share = |v: usize, count: usize| v as f32 / map.size as f32 * (count - 1) as f32;
            let (px, py) = (share(x, width), share(map.size - z, height));
            let (column, row, fx, fy) = (px as usize, py as usize, px.fract(), py.fract());
            let line = |row| value(column, row) * (1.0 - fx) + value(column + 1, row) * fx;
            let found = line(row) * (1.0 - fy) + line(row + 1) * fy;
            map.heights[z * (map.size + 1) + x] = (found.clamp(0.0, 1.0) * most * HEIGHT_STEPS as f32).round().clamp(0.0, 65535.0) as u16;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use data::map::Object;
    use data::node::Node;

    fn flat(size: usize) -> Map {
        Map { size, heights: vec![920; (size + 1) * (size + 1)], textures: vec!["grass".into()], flights: Default::default(), tiles: vec![0; size * size], priorities: vec![0; size * size], environment: Node::default(), camera: Node::default(), settings: String::new(), objects: Vec::new() }
    }

    const MIDDLE: Brush = Brush { x: 64.0, z: 64.0, radius: 16.0, square: false };

    #[test]
    fn slow_strokes_add_up() {
        let mut map = flat(32);
        let mut rest = Vec::new();
        for _ in 0..1000 {
            shape(&mut map, &mut rest, MIDDLE, Shape::Raise, 0.001, 0.0, 0);
        }
        assert!((map.height(16, 16) - 11.0).abs() < 0.03, "{}", map.height(16, 16));
        assert_eq!(map.height(21, 16), 10.0);
        assert!(map.height(18, 16) > 10.1 && map.height(18, 16) < 10.9);
    }

    #[test]
    fn hills_are_smoothed_and_flattened() {
        let mut map = flat(32);
        let mut rest = Vec::new();
        shape(&mut map, &mut rest, Brush { radius: 5.0, ..MIDDLE }, Shape::Raise, 20.0, 0.0, 0);
        let peak = map.height(16, 16);
        shape(&mut map, &mut rest, MIDDLE, Shape::Smooth, 100.0, 0.0, 0);
        assert!(map.height(16, 16) < peak - 5.0);
        shape(&mut map, &mut rest, MIDDLE, Shape::Flatten, 100.0, 12.0, 0);
        assert_eq!((map.height(16, 16), map.height(18, 17)), (12.0, 12.0));
        // Brushes may reach over the edge.
        for x in [-50.0, 0.0, 128.0, 500.0] {
            shape(&mut map, &mut rest, Brush { x, ..MIDDLE }, Shape::Roughen, 1.0, 0.0, 5);
            paint(&mut map, Brush { x, ..MIDDLE }, "sand", true);
        }
    }

    #[test]
    fn textures_are_painted_filled_and_replaced() {
        let mut map = flat(16);
        paint(&mut map, Brush { x: 32.0, z: 32.0, radius: 9.0, square: true }, "sand", true);
        assert_eq!(texture_at(&map, 33.0, 33.0), Some("sand"));
        assert_eq!((texture_at(&map, 2.0, 2.0), texture_at(&map, -1.0, 2.0)), (Some("grass"), None));
        assert!(map.priorities[8 * 16 + 8] > map.priorities[0]);
        fill(&mut map, 33.0, 33.0, "snow");
        assert!(map.tiles.iter().all(|t| map.textures[usize::from(*t)] != "sand"));
        replace(&mut map, 1.0, 1.0, "earth");
        forget_unused(&mut map);
        assert_eq!(map.textures, ["snow", "earth"]);
        assert_eq!((texture_at(&map, 1.0, 1.0), texture_at(&map, 33.0, 33.0)), (Some("earth"), Some("snow")));
    }

    #[test]
    fn a_map_grows_around_its_middle() {
        let mut map = flat(16);
        let object = |id, x: i32| Object { id, template: "gaia/tree/oak".into(), player: 0, x: x << 16, z: 8 << 16, angle: 0, garrison: vec![], groups: [0, 0] };
        map.objects = vec![object(1, 4), object(2, 60)];
        map.heights[0] = 92;
        resize(&mut map, 32, [8, 8]);
        assert_eq!((map.heights.len(), map.tiles.len(), map.objects.len()), (33 * 33, 32 * 32, 2));
        assert_eq!((map.height(8, 8), map.height(0, 0), map.height(9, 9)), (1.0, 1.0, 10.0));
        assert_eq!(map.objects[0].x >> 16, 36);
        resize(&mut map, 16, [-8, -8]);
        assert_eq!((map.objects[0].x >> 16, map.height(0, 0)), (4, 1.0));
        resize(&mut map, 16, [-4, 0]);
        assert_eq!(map.objects.len(), 1);
    }

    #[test]
    fn a_picture_becomes_land() {
        let mut map = flat(16);
        // Bright in the north-east.
        from_picture(&mut map, &[0.0, 1.0, 0.0, 0.0], 2, 2, 50.0);
        assert_eq!((map.height(16, 16), map.height(0, 16), map.height(16, 0)), (50.0, 0.0, 0.0));
        assert!((map.height(8, 8) - 12.5).abs() < 0.05);
    }
}
