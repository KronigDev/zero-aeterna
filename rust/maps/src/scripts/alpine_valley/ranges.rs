//! Mountain ranges at random places that never enclose any area.
//!
//! The places where ranges can begin or end are the points of a graph, and every possible range is an edge of it. At first almost all points
//! are connected. Whenever a range was created, all possible ranges that cross it, that leave too little room to pass or that meet too many
//! others are removed, until nothing is left.
use super::super::common::*;

/// Numbers of the points at both ends.
type Edge = (usize, usize);

pub struct Ranges<P> {
    /// Places where ranges can begin and end. The first ones, one per player, lie between neighbouring players.
    pub points: Vec<Vec2>,
    pub width: f64,
    /// Room between two ranges that do not meet.
    pub passage: f64,
    pub painter: P,
    pub constraint: Constraint,
}

impl<P: Painter> Ranges<P> {
    /// How many ranges can meet in one point.
    const MEETING: usize = 3;

    pub fn create(&self, map: &RandomMap) {
        let count = self.points.len();
        let players = map.player_count();
        let mut possible: Vec<Edge> = (0..count).flat_map(|i| (players.max(i + 1)..count).map(move |j| (i, j))).collect();
        // Neighbouring players must not be connected, so these count as if there was a range already.
        let neighbours = |i: usize, j: usize| i < players && j < players && i.abs_diff(j) == 1;
        let mut connected: Vec<Vec<bool>> = (0..count).map(|i| (0..count).map(|j| neighbours(i, j)).collect()).collect();
        let mut meeting = vec![0; count];
        map.log(&format!("Creating mountainrange with {} possible edges", possible.len()));

        let total = possible.len() as f64;
        while !possible.is_empty() {
            map.progress((35.0 - 15.0 * possible.len() as f64 / total) as u8);
            let index = map.random.below(0, possible.len()) as usize;
            let edge = possible[index];
            connect(&mut connected, edge, true);
            if meeting[edge.0] < Self::MEETING
                && meeting[edge.1] < Self::MEETING
                && !has_circle(edge.0, &connected)
                && self.create_range(map, edge)
            {
                meeting[edge.0] += 1;
                meeting[edge.1] += 1;
                possible.retain(|other| *other != edge && !self.are_too_close(edge, *other));
            } else {
                connect(&mut connected, edge, false);
                possible.remove(index);
            }
        }
    }

    /// Whether two ranges cross or leave too little room between them.
    fn are_too_close(&self, edge: Edge, other: Edge) -> bool {
        let apart = self.width + self.passage;
        let (start, end) = (self.points[edge.0], self.points[edge.1]);
        let is_near = |point: usize| distance_from_line(start, end, self.points[point]) < apart;
        let ends = |point: usize| point == edge.0 || point == edge.1;
        match (ends(other.0), ends(other.1)) {
            (false, false) => lines_touch(start, end, self.points[other.0], self.points[other.1], apart),
            (true, false) => is_near(other.1),
            (false, true) => is_near(other.0),
            (true, true) => false,
        }
    }

    fn create_range(&self, map: &RandomMap, (start, end): Edge) -> bool {
        let (start, end) = (self.points[start], self.points[end]);
        if map
            .create_area(
                path(start, end, self.width, 0.4, map.scale(3, 12), 0.1, 0.1, 0.1),
                &self.painter,
                &self.constraint,
            )
            .is_empty()
        {
            return false;
        }
        for point in [start, end] {
            let foot = clump(disk_area(self.width / 2.0), 0.95, 0.6, f64::INFINITY).at(point);
            map.create_area(foot, &self.painter, &self.constraint);
        }
        true
    }
}

fn connect(connected: &mut [Vec<bool>], (start, end): Edge, value: bool) {
    connected[start][end] = value;
    connected[end][start] = value;
}

/// Whether ranges that can be reached from the point enclose an area.
fn has_circle(start: usize, connected: &[Vec<bool>]) -> bool {
    // Every reached point and from where it was reached
    let mut reached = vec![(start, None)];
    let mut open = vec![start];
    while let Some(point) = open.pop() {
        let from = reached
            .iter()
            .rev()
            .find(|(reached, _)| *reached == point)
            .and_then(|(_, from)| *from);
        for next in (0..connected.len()).filter(|next| connected[point][*next] && Some(*next) != from) {
            if reached.iter().any(|(point, _)| *point == next) {
                return true;
            }
            open.push(next);
            reached.push((next, Some(point)));
        }
    }
    false
}
