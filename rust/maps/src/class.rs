//! Classes mark tiles, so that later steps can keep away from them or stay on them.
use crate::map::RandomMap;
use crate::mask::Mask;
use crate::vector::{Number, Vec2};
use std::cell::Cell;

/// One of the classes of a map.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct TileClass(pub(crate) usize);

/// One bit per tile.
pub(crate) struct Marks {
    size: usize,
    words: usize,
    bits: Vec<Cell<u64>>,
    /// Marked tiles per row.
    rows: Vec<Cell<u32>>,
}

impl Marks {
    pub fn new(size: usize) -> Self {
        let words = size.div_ceil(64);
        Self {
            size,
            words,
            bits: vec![Cell::new(0); words * size],
            rows: vec![Cell::new(0); size],
        }
    }

    fn bit(&self, at: Vec2) -> Option<(&Cell<u64>, u64)> {
        let inside = at.x >= 0.0 && at.y >= 0.0 && at.x < self.size as f64 && at.y < self.size as f64;
        inside.then(|| {
            (
                &self.bits[at.y as usize * self.words + at.x as usize / 64],
                1 << (at.x as usize % 64),
            )
        })
    }

    pub fn has(&self, at: Vec2) -> bool {
        self.bit(at).is_some_and(|(word, bit)| word.get() & bit != 0)
    }

    pub fn set(&self, at: Vec2, marked: bool) {
        if self.has(at) != marked
            && let Some((word, bit)) = self.bit(at)
        {
            word.set(word.get() ^ bit);
            let row = &self.rows[at.y as usize];
            row.set(if marked { row.get() + 1 } else { row.get() - 1 });
        }
    }

    /// All marked or all other tiles.
    pub fn mask(&self, marked: bool) -> Mask {
        Mask::from_bits(
            self.size,
            self.bits.iter().map(|word| if marked { word.get() } else { !word.get() }),
        )
    }

    /// First and last tile of every row that is at least partly inside the circle.
    fn spans(&self, center: Vec2, radius: f64) -> impl Iterator<Item = (usize, usize, usize)> {
        let last = self.size as f64 - 1.0;
        let (from, to) = ((center.y - radius).ceil().max(0.0), (center.y + radius).floor().min(last));
        crate::vector::times(to - from + 1.0).filter_map(move |i| {
            let y = from + i as f64;
            let half = (radius * radius - (y - center.y) * (y - center.y)).max(0.0).sqrt();
            let (left, right) = ((center.x - half).ceil().max(0.0), (center.x + half).floor().min(last));
            (left <= right).then_some((y as usize, left as usize, right as usize))
        })
    }

    fn row(&self, y: usize, left: usize, right: usize) -> impl Iterator<Item = (u64, u64)> {
        (left / 64..=right / 64).map(move |word| {
            let mask =
                (if word == left / 64 { !0 << (left % 64) } else { !0 }) & (if word == right / 64 { !0 >> (63 - right % 64) } else { !0 });
            (self.bits[y * self.words + word].get() & mask, mask)
        })
    }

    pub fn count(&self, center: Vec2, radius: f64) -> u32 {
        self.spans(center, radius)
            .flat_map(|(y, left, right)| self.row(y, left, right))
            .map(|(marked, _)| marked.count_ones())
            .sum()
    }

    pub fn any_marked(&self, center: Vec2, radius: f64) -> bool {
        self.spans(center, radius)
            .any(|(y, left, right)| self.rows[y].get() > 0 && self.row(y, left, right).any(|(marked, _)| marked != 0))
    }

    pub fn any_unmarked(&self, center: Vec2, radius: f64) -> bool {
        self.spans(center, radius).any(|(y, left, right)| {
            (self.rows[y].get() as usize) < self.size && self.row(y, left, right).any(|(marked, all)| marked != all)
        })
    }
}

impl RandomMap<'_> {
    pub fn new_class(&self) -> TileClass {
        let mut classes = self.classes.borrow_mut();
        classes.push(Marks::new(self.side()));
        TileClass(classes.len() - 1)
    }

    pub fn mark(&self, class: TileClass, at: Vec2) {
        self.classes.borrow()[class.0].set(at, true);
    }

    pub fn unmark(&self, class: TileClass, at: Vec2) {
        self.classes.borrow()[class.0].set(at, false);
    }

    pub fn is_marked(&self, class: TileClass, at: Vec2) -> bool {
        self.classes.borrow()[class.0].has(at)
    }

    /// Number of marked tiles in a circle.
    pub fn count_marked(&self, class: TileClass, center: Vec2, radius: impl Number) -> f64 {
        self.classes.borrow()[class.0].count(center, radius.number()).into()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::vector::vec2;

    #[test]
    fn finds_marked_tiles_in_a_circle() {
        let marks = Marks::new(128);
        for (x, y) in [(63, 5), (64, 5), (70, 9), (70, 9)] {
            marks.set(vec2(x, y), true);
        }
        assert_eq!(
            (
                marks.count(vec2(64, 5), 1.0),
                marks.count(vec2(66, 7), 5.0),
                marks.count(vec2(70, 9), 0.0)
            ),
            (2, 3, 1)
        );
        assert!(marks.any_marked(vec2(60, 5), 3.0) && !marks.any_marked(vec2(60, 5), 2.9));
        marks.set(vec2(63, 5), false);
        assert!(!marks.has(vec2(63, 5)) && marks.any_unmarked(vec2(64, 5), 1.0) && !marks.any_unmarked(vec2(64, 5), 0.5));
        assert!(!marks.any_marked(vec2(-20, 5), 3.0));
    }
}
