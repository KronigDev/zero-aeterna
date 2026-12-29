//! Finds the shortest way over long distances (jump point search on cells of one game unit).
use crate::bits::{Bits, jump};
use crate::fixed::{Fixed, PI, Vec2, sin_cos};
use crate::ground::{Layer, Rect, Regions};
use std::cell::RefCell;
use std::cmp::Reverse;
use std::collections::BinaryHeap;

const STRAIGHT: u32 = 10_000;
const DIAGONAL: u32 = 14_142;

/// Where a unit wants to get to.
#[derive(Clone, Copy, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub enum Goal {
    Point(Vec2),
    /// Not farther from the center than the radius.
    Within(Vec2, Fixed),
    /// At least the radius away from the center.
    Beyond(Vec2, Fixed),
    /// Inside a rectangle that is larger by the distance on every side.
    Near(Rect, Fixed),
    /// Outside a rectangle that is larger by the distance on every side.
    Outside(Rect, Fixed),
}

impl Goal {
    /// The place that fulfils the goal and is closest to `from`.
    pub fn nearest(&self, from: Vec2) -> Vec2 {
        match *self {
            Goal::Point(p) => p,
            Goal::Within(center, radius) if (from - center).length() > radius => center + (from - center).with_length(radius),
            Goal::Beyond(center, radius) if (from - center).length() < radius => {
                let away = if from == center { Vec2::new(Fixed::ONE, Fixed::ZERO) } else { from - center };
                center + away.with_length(radius)
            }
            Goal::Near(rect, distance) => rect.nearest(from, distance),
            Goal::Outside(rect, distance) => rect.nearest_outside(from, distance),
            Goal::Within(..) | Goal::Beyond(..) => from,
        }
    }

    pub fn distance(&self, from: Vec2) -> Fixed {
        (self.nearest(from) - from).length()
    }

    /// Places at the edge of the goal on all of its sides.
    fn edge(&self) -> Vec<Vec2> {
        match *self {
            Goal::Within(center, radius) => {
                let count = (radius * 8).floor().clamp(8, 64);
                (0..count).map(|i| sin_cos(PI * (2 * i) / count)).map(|(sin, cos)| center + Vec2::new(cos * radius, sin * radius)).collect()
            }
            Goal::Near(rect, distance) => {
                let half = Vec2::new(rect.half.x + distance, rect.half.z + distance);
                let count = (half.x.max(half.z) * 3).floor().clamp(4, 32);
                let along = |half: Fixed, i: i32| half * (2 * i - count) / count;
                (0..count).flat_map(|i| [(along(half.x, i), -half.z), (half.x, along(half.z, i)), (-along(half.x, i), half.z), (-half.x, -along(half.z, i))]).map(|(x, z)| rect.global(Vec2::new(x, z))).collect()
            }
            _ => Vec::new(),
        }
    }

    /// Where a way to the goal ends, as a place and its cell. Usually this is the closest place of the goal, but if that one is taken, any
    /// other place at its edge will do. If nothing of the goal is in the region, the way ends as close to it as possible. `on_map` gives
    /// the coordinates of a place on the map with the regions and `place` those of the middle of a cell in the world.
    pub fn end(&self, regions: &Regions, region: Option<u32>, from: Vec2, on_map: impl Fn(Vec2) -> Vec2, place: impl Fn((i32, i32)) -> Vec2) -> Option<(Vec2, (i32, i32))> {
        let cell = |p: Vec2| (on_map(p).x.floor(), on_map(p).z.floor());
        let wish = self.nearest(from);
        let closest = regions.nearest(on_map(wish), region)?;
        if cell(wish) == closest {
            return Some((wish, closest));
        }
        let beside = (place(closest), closest);
        if self.distance(beside.0) <= Fixed::ONE / 4 {
            return Some(beside);
        }
        let is_free = |p: &Vec2| regions.of(cell(*p).0, cell(*p).1).is_some_and(|r| Some(r) == region);
        let elsewhere = self.edge().into_iter().filter(is_free).min_by_key(|p| (*p - from).square());
        Some(elsewhere.map_or(beside, |p| (p, cell(p))))
    }
}

/// Memory of a search, kept to avoid clearing millions of cells every time.
#[derive(Default)]
struct Search {
    round: u32,
    /// Round in which the cell was last reached, cost so far and previous cell.
    seen: Vec<(u32, u32, u32)>,
    open: BinaryHeap<Reverse<(u32, u32)>>,
}

thread_local! {
    static SEARCH: RefCell<Search> = RefCell::default();
}

struct Step<'a> {
    layer: &'a Layer,
    size: i32,
    goal: (i32, i32),
    search: &'a mut Search,
}

fn octile(dx: i32, dz: i32) -> u32 {
    let (dx, dz) = (dx.unsigned_abs(), dz.unsigned_abs());
    dx.max(dz) * STRAIGHT + dx.min(dz) * (DIAGONAL - STRAIGHT)
}

impl Step<'_> {
    fn reach(&mut self, from: (i32, i32), to: (i32, i32), cost: u32) -> u32 {
        let cost = cost + octile(to.0 - from.0, to.1 - from.1);
        let cell = &mut self.search.seen[(to.1 * self.size + to.0) as usize];
        if cell.0 != self.search.round || cost < cell.1 {
            *cell = (self.search.round, cost, (from.1 * self.size + from.0) as u32);
            let estimate = cost + octile(self.goal.0 - to.0, self.goal.1 - to.1);
            self.search.open.push(Reverse((estimate, (to.1 * self.size + to.0) as u32)));
        }
        cost
    }

    fn along_x(&self, x: i32, z: i32, direction: i32) -> Option<(i32, i32)> {
        jump(&self.layer.blocked, z, x, direction > 0, (self.goal.1 == z).then_some(self.goal.0)).map(|x| (x, z))
    }

    fn along_z(&self, x: i32, z: i32, direction: i32) -> Option<(i32, i32)> {
        jump(&self.layer.turned, x, z, direction > 0, (self.goal.0 == x).then_some(self.goal.1)).map(|z| (x, z))
    }

    fn straight(&mut self, x: i32, z: i32, dx: i32, dz: i32, cost: u32) {
        if let Some(to) = if dx != 0 { self.along_x(x, z, dx) } else { self.along_z(x, z, dz) } {
            self.reach((x, z), to, cost);
        }
    }

    fn diagonal(&mut self, x: i32, z: i32, dx: i32, dz: i32, cost: u32) {
        let blocked = |x, z| self.layer.blocked.get(x, z);
        let (mut nx, mut nz) = (x + dx, z + dz);
        // Never cut the corner of an obstacle.
        while !blocked(nx, nz) && !blocked(nx - dx, nz) && !blocked(nx, nz - dz) {
            if (nx, nz) == self.goal {
                self.reach((x, z), (nx, nz), cost);
                return;
            }
            let (side, up) = (self.along_x(nx, nz, dx), self.along_z(nx, nz, dz));
            if side.is_some() || up.is_some() {
                let here = self.reach((x, z), (nx, nz), cost);
                for to in [side, up].into_iter().flatten() {
                    self.reach((nx, nz), to, here);
                }
                return;
            }
            (nx, nz) = (nx + dx, nz + dz);
        }
    }

    fn expand(&mut self, x: i32, z: i32, (dx, dz): (i32, i32), cost: u32) {
        let blocked = |x, z| self.layer.blocked.get(x, z);
        match (dx, dz) {
            (0, 0) => {
                for (dx, dz) in [(1, 0), (-1, 0), (0, 1), (0, -1)] {
                    self.straight(x, z, dx, dz, cost);
                }
                for (dx, dz) in [(1, 1), (1, -1), (-1, 1), (-1, -1)] {
                    self.diagonal(x, z, dx, dz, cost);
                }
            }
            (dx, 0) => {
                for side in [-1, 1].into_iter().filter(|side| blocked(x - dx, z + side)).collect::<Vec<_>>() {
                    self.diagonal(x, z, dx, side, cost);
                    self.straight(x, z, 0, side, cost);
                }
                self.straight(x, z, dx, 0, cost);
            }
            (0, dz) => {
                for side in [-1, 1].into_iter().filter(|side| blocked(x + side, z - dz)).collect::<Vec<_>>() {
                    self.diagonal(x, z, side, dz, cost);
                    self.straight(x, z, side, 0, cost);
                }
                self.straight(x, z, 0, dz, cost);
            }
            (dx, dz) => {
                self.straight(x, z, dx, 0, cost);
                self.straight(x, z, 0, dz, cost);
                self.diagonal(x, z, dx, dz, cost);
            }
        }
    }
}

/// Cells of the shortest way from the goal back to the start and its cost.
pub fn cells(layer: &Layer, start: (i32, i32), goal: (i32, i32)) -> Option<(Vec<(i32, i32)>, u32)> {
    let size = layer.blocked.size();
    SEARCH.with_borrow_mut(|search| {
        if search.seen.len() != (size * size) as usize || search.round == u32::MAX {
            *search = Search { round: 0, seen: vec![(0, 0, 0); (size * size) as usize], open: BinaryHeap::new() };
        }
        search.round += 1;
        search.open.clear();
        let mut step = Step { layer, size, goal, search };
        let number = |(x, z): (i32, i32)| (z * size + x) as u32;
        let cell = |n: u32| (n as i32 % size, n as i32 / size);
        step.reach(start, start, 0);
        while let Some(Reverse((estimate, n))) = step.search.open.pop() {
            let (x, z) = cell(n);
            let (_, cost, before) = step.search.seen[n as usize];
            if estimate > cost + octile(goal.0 - x, goal.1 - z) {
                continue;
            }
            if (x, z) == goal {
                let mut way = vec![goal];
                let mut at = n;
                while at != number(start) {
                    at = step.search.seen[at as usize].2;
                    way.push(cell(at));
                }
                return Some((way, cost));
            }
            let before = cell(before);
            step.expand(x, z, ((x - before.0).signum(), (z - before.1).signum()), cost);
        }
        None
    })
}

/// Whether a straight line only crosses free cells.
pub fn line_is_free(blocked: &Bits, from: Vec2, to: Vec2) -> bool {
    let (mut x, mut z) = (from.x.floor(), from.z.floor());
    let (x1, z1) = (to.x.floor(), to.z.floor());
    if blocked.get(x, z) {
        return false;
    }
    let (dx, dz) = (i64::from(to.x.0) - i64::from(from.x.0), i64::from(to.z.0) - i64::from(from.z.0));
    let (sx, sz) = (dx.signum() as i32, dz.signum() as i32);
    // Distance to the next cell border along each axis.
    let rest = |at: Fixed, cell: i32, s: i32| i64::from(if s > 0 { ((cell + 1) << 16) - at.0 } else { at.0 - (cell << 16) });
    let (mut rx, mut rz) = (rest(from.x, x, sx), rest(from.z, z, sz));
    while (x, z) != (x1, z1) {
        // Compare the times at which the two borders are crossed without dividing.
        let (tx, tz) = (rx * dz.abs(), rz * dx.abs());
        let (step_x, step_z) = (x != x1 && (tx <= tz || z == z1), z != z1 && (tz <= tx || x == x1));
        if step_x && step_z && (blocked.get(x + sx, z) || blocked.get(x, z + sz)) {
            return false;
        }
        if step_x {
            x += sx;
            rx += 1 << 16;
        }
        if step_z {
            z += sz;
            rz += 1 << 16;
        }
        if blocked.get(x, z) {
            return false;
        }
    }
    true
}

fn center((x, z): (i32, i32)) -> Vec2 {
    Vec2::new(Fixed::int(x) + Fixed::ONE / 2, Fixed::int(z) + Fixed::ONE / 2)
}

/// The way from a place to a goal as corners, the last one first. If the goal cannot be reached,
/// the way leads as close to it as possible.
pub fn find(layer: &Layer, from: Vec2, goal: &Goal) -> Vec<Vec2> {
    let Some(start) = layer.regions.nearest(from, None) else { return Vec::new() };
    let region = layer.regions.of(start.0, start.1);
    let Some((target, end)) = goal.end(&layer.regions, region, from, |p| p, center) else { return Vec::new() };
    let Some((way, _)) = cells(layer, start, end) else { return Vec::new() };
    let mut corners: Vec<Vec2> = way.into_iter().map(center).collect();
    corners[0] = target;
    let last = corners.len() - 1;
    // Units that stand in a blocked cell first have to leave it.
    corners[last] = if (from.x.floor(), from.z.floor()) == start { from } else { corners[last] };
    let mut straight = vec![target];
    for k in 1..corners.len() {
        let kept = *straight.last().unwrap();
        if k + 1 < corners.len() && !line_is_free(&layer.blocked, kept, corners[k + 1]) {
            straight.push(corners[k]);
        }
    }
    if corners[last] != from && last > 0 {
        straight.push(corners[last]);
    }
    straight
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ground::Ground;

    fn random_map(seed: u64, size: i32, share: u64) -> Bits {
        let mut state = seed;
        let mut random = || {
            state = state.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            state >> 33
        };
        let mut blocked = Bits::new(size);
        for z in 0..size {
            for x in 0..size {
                blocked.set(x, z, x == 0 || z == 0 || x == size - 1 || z == size - 1 || random() % 100 < share);
            }
        }
        blocked
    }

    /// Slow but obviously correct.
    fn dijkstra(blocked: &Bits, start: (i32, i32), goal: (i32, i32)) -> Option<u32> {
        let mut cost = std::collections::HashMap::from([(start, 0)]);
        let mut open = BinaryHeap::from([Reverse((0u32, start))]);
        while let Some(Reverse((c, (x, z)))) = open.pop() {
            if (x, z) == goal {
                return Some(c);
            }
            for (dx, dz) in (-1..=1).flat_map(|dx| (-1..=1).map(move |dz| (dx, dz))).filter(|d| *d != (0, 0)) {
                let to = (x + dx, z + dz);
                if blocked.get(to.0, to.1) || blocked.get(x + dx, z) || blocked.get(x, z + dz) {
                    continue;
                }
                let next = c + octile(dx, dz);
                if cost.get(&to).is_none_or(|old| next < *old) {
                    cost.insert(to, next);
                    open.push(Reverse((next, to)));
                }
            }
        }
        None
    }

    #[test]
    fn always_finds_the_shortest_way() {
        let mut found = 0;
        for seed in 0..400 {
            let blocked = random_map(seed, 80, 5 + seed % 40);
            let layer = Layer::from_blocked(blocked.clone());
            let start = layer.regions.nearest(Vec2::new(Fixed::int(5), Fixed::int(6)), None).unwrap();
            let goal = layer.regions.nearest(Vec2::new(Fixed::int(70), Fixed::int((seed * 7 % 70) as i32 + 4)), None).unwrap();
            let expected = dijkstra(&blocked, start, goal);
            assert_eq!(cells(&layer, start, goal).map(|(_, cost)| cost), expected, "map {seed}");
            assert_eq!(expected.is_some(), layer.regions.of(start.0, start.1) == layer.regions.of(goal.0, goal.1));
            found += usize::from(expected.is_some());
        }
        assert!(found > 200, "only {found} maps had a way");
    }

    #[test]
    fn ways_are_free_and_end_at_the_goal() {
        let mut moved = 0;
        for seed in 0..200 {
            let layer = Layer::from_blocked(random_map(seed, 150, 4 + seed % 25));
            let from = center(layer.regions.nearest(Vec2::new(Fixed::int(10), Fixed::int(75)), None).unwrap());
            let goal = Goal::Within(Vec2::new(Fixed::int(130), Fixed::int(70)), Fixed::int(8));
            let mut way = find(&layer, from, &goal);
            let mut at = from;
            while let Some(next) = way.pop() {
                assert!(line_is_free(&layer.blocked, at, next), "map {seed}: {at:?} {next:?}");
                at = next;
            }
            // The way ends inside if that is possible, otherwise at the best place that can be reached at all.
            let region = layer.regions.of(from.x.floor(), from.z.floor());
            let best = layer.regions.nearest(goal.nearest(from), region).unwrap();
            assert!(goal.distance(at) <= Fixed::ONE / 4 || (at.x.floor(), at.z.floor()) == best, "map {seed}");
            moved += usize::from(at != from);
        }
        assert!(moved > 180, "only {moved} of 200 moved");
    }

    #[test]
    fn any_side_of_the_goal_will_do() {
        // A wall in front of the goal with an opening behind it: the closest place is taken by a small enclosed yard.
        let mut blocked = Bits::new(80);
        for i in 0..80 {
            for (x, z) in [(i, 0), (i, 79), (0, i), (79, i)] {
                blocked.set(x, z, true);
            }
        }
        for i in 30..=40 {
            for (x, z) in [(30, i), (40, i), (i, 30), (i, 40)] {
                blocked.set(x, z, true);
            }
        }
        let layer = Layer::from_blocked(blocked);
        let from = Vec2::new(Fixed::int(10), Fixed::int(35));
        let place = |x: i32, z: i32| Vec2::new(Fixed::int(x), Fixed::int(z));
        for goal in [Goal::Within(place(42, 35), Fixed::int(8)), Goal::Near(Rect::new(place(42, 35), Fixed::ZERO, Fixed::int(4), Fixed::int(4)), Fixed::int(6))] {
            let end = find(&layer, from, &goal)[0];
            assert!(goal.distance(end) <= Fixed::ONE / 4, "{goal:?} {end:?}");
        }
    }

    #[test]
    fn unreachable_goals_are_approached() {
        let mut ground = Ground::new(64, vec![1000; 65 * 65], Fixed::ZERO, false);
        let wall = crate::ground::Obstacle { rect: Rect::new(Vec2::new(Fixed::int(128), Fixed::int(128)), Fixed::ZERO, Fixed::int(4), Fixed::int(256)), blocks_paths: true, blocks_buildings: true };
        ground.update(&[wall.rect], [wall].iter());
        let layer = ground.layer(crate::ground::Use::Walk(crate::kind::Passability::Default));
        let way = find(layer, Vec2::new(Fixed::int(40), Fixed::int(100)), &Goal::Point(Vec2::new(Fixed::int(200), Fixed::int(100))));
        assert_eq!(way.len(), 1);
        assert!((way[0].x - Fixed::int(124)).0.abs() < 2 << 16 && way[0].z.floor() == 100, "{way:?}");
    }
}
