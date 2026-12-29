//! A square map of yes/no values, 64 cells per machine word.

#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Bits {
    size: i32,
    words: usize,
    data: Vec<u64>,
}

impl Bits {
    pub fn new(size: i32) -> Self {
        let words = (size as usize).div_ceil(64);
        Self { size, words, data: vec![0; words * size as usize] }
    }

    pub fn size(&self) -> i32 {
        self.size
    }

    pub fn row(&self, z: i32) -> &[u64] {
        &self.data[z as usize * self.words..][..self.words]
    }

    fn row_mut(&mut self, z: i32) -> &mut [u64] {
        &mut self.data[z as usize * self.words..][..self.words]
    }

    /// Everything outside the map counts as set.
    pub fn get(&self, x: i32, z: i32) -> bool {
        x < 0 || z < 0 || x >= self.size || z >= self.size || self.data[z as usize * self.words + x as usize / 64] >> (x & 63) & 1 == 1
    }

    pub fn set(&mut self, x: i32, z: i32, value: bool) {
        let word = &mut self.data[z as usize * self.words + x as usize / 64];
        if value { *word |= 1 << (x & 63) } else { *word &= !(1 << (x & 63)) }
    }

    /// Set the cells from `from` up to but not including `to`; parts outside the map are ignored.
    pub fn fill(&mut self, z: i32, from: i32, to: i32) {
        let (from, to) = (from.max(0), to.min(self.size));
        if z < 0 || z >= self.size || from >= to {
            return;
        }
        for (word, mask) in masks(from, to) {
            self.row_mut(z)[word] |= mask;
        }
    }

    /// Whether all cells of a row from `from` up to but not including `to` are set; both have to be on the map.
    pub fn is_filled(&self, z: i32, from: i32, to: i32) -> bool {
        from >= to || masks(from, to).all(|(word, mask)| self.row(z)[word] & mask == mask)
    }

    /// Set all cells that are set in another map of the same size.
    pub fn merge(&mut self, other: &Self) {
        self.data.iter_mut().zip(&other.data).for_each(|(a, b)| *a |= b);
    }

    /// Clear all cells that are set in another map of the same size.
    pub fn remove(&mut self, other: &Self) {
        self.data.iter_mut().zip(&other.data).for_each(|(a, b)| *a &= !b);
    }

    pub fn clear(&mut self) {
        self.data.fill(0);
    }

    pub fn count(&self) -> u32 {
        self.data.iter().map(|w| w.count_ones()).sum()
    }

    /// Take over the cells of a rectangle from another map; the upper limits are not included.
    pub fn restore(&mut self, from: &Bits, (x0, z0, x1, z1): (i32, i32, i32, i32)) {
        for z in z0.max(0)..z1.min(self.size) {
            for (word, mask) in masks(x0.max(0), x1.min(self.size)) {
                let new = from.row(z)[word] & mask;
                let old = &mut self.row_mut(z)[word];
                *old = *old & !mask | new;
            }
        }
    }

    /// A square part as a map of its own. `x` and `size` have to be multiples of 64; everything outside of this map is set.
    pub fn part(&self, x: i32, z: i32, size: i32) -> Self {
        let mut part = Self::new(size);
        let start = x as usize / 64;
        for row in 0..size {
            if z + row >= self.size {
                part.fill(row, 0, size);
                continue;
            }
            let from = self.row(z + row).get(start..).unwrap_or(&[]);
            part.row_mut(row).iter_mut().zip(from).for_each(|(new, old)| *new = *old);
            part.fill(row, self.size - x, size);
        }
        part
    }

    /// The same map with x and z exchanged.
    pub fn turned(&self) -> Self {
        let mut turned = Self::new(self.size);
        for z in 0..self.size {
            for x in self.ones(z) {
                turned.set(z, x, true);
            }
        }
        turned
    }

    /// All set cells of a row.
    pub fn ones(&self, z: i32) -> impl Iterator<Item = i32> {
        self.row(z).iter().enumerate().flat_map(|(i, &word)| {
            std::iter::successors(Some(word), |w| Some(w & w.wrapping_sub(1))).take_while(|w| *w != 0).map(move |w| i as i32 * 64 + w.trailing_zeros() as i32)
        })
    }

    /// Spread all set cells by `reach` cells along the rows.
    pub fn widen(&mut self, reach: i32) {
        // The last word of a row may be longer than the map.
        let inside = u64::MAX >> ((64 - self.size % 64) % 64);
        let mut old = vec![0; self.words];
        for z in 0..self.size {
            for _ in 0..reach {
                old.copy_from_slice(self.row(z));
                let row = self.row_mut(z);
                for (i, word) in row.iter_mut().enumerate() {
                    *word |= shifted_up(&old, i) | shifted_down(&old, i);
                }
                if let Some(last) = row.last_mut() {
                    *last &= inside;
                }
            }
        }
    }

    /// Set all cells that are set in another map of the same size after moving it up by some rows.
    pub fn merge_shifted(&mut self, other: &Self, rows: i32) {
        for z in rows.max(0)..(self.size + rows).min(self.size) {
            self.row_mut(z).iter_mut().zip(other.row(z - rows)).for_each(|(a, b)| *a |= b);
        }
    }

    /// Spread all set cells by `reach` cells in every direction, corners included.
    pub fn grow(&mut self, reach: i32) {
        self.widen(reach);
        let old = self.clone();
        for z in 0..self.size {
            for other in (z - reach).max(0)..=(z + reach).min(self.size - 1) {
                for i in 0..self.words {
                    self.data[z as usize * self.words + i] |= old.row(other)[i];
                }
            }
        }
    }
}

/// Bit n of the result is bit n-1 of the row.
fn shifted_up(row: &[u64], i: usize) -> u64 {
    row[i] << 1 | if i > 0 { row[i - 1] >> 63 } else { 0 }
}

/// Bit n of the result is bit n+1 of the row.
fn shifted_down(row: &[u64], i: usize) -> u64 {
    row[i] >> 1 | row.get(i + 1).map_or(0, |next| next << 63)
}

fn masks(from: i32, to: i32) -> impl Iterator<Item = (usize, u64)> {
    (from / 64..=(to - 1).max(from) / 64).filter(move |_| from < to).map(move |word| {
        let (low, high) = ((from - word * 64).max(0), (to - word * 64).min(64));
        (word as usize, (u64::MAX >> (64 - (high - low))) << low)
    })
}

/// Walk along a row from `from` until something interesting happens. Set bits are blocked.
///
/// Returns the goal if it is on the way, or the first cell where a way around an obstacle opens to one side.
/// Returns nothing if the walk ends at a blocked cell before that. The edge of the map must be blocked.
pub fn jump(blocked: &Bits, line: i32, from: i32, forward: bool, goal: Option<i32>) -> Option<i32> {
    let (below, here, above) = (blocked.row(line - 1), blocked.row(line), blocked.row(line + 1));
    let opening = |i: usize| {
        let behind = |row| if forward { shifted_up(row, i) } else { shifted_down(row, i) };
        behind(below) & !below[i] | behind(above) & !above[i]
    };
    let start = if forward { from + 1 } else { from - 1 };
    let mut i = start as usize / 64;
    let mut mask = if forward { u64::MAX << (start & 63) } else { u64::MAX >> (63 - (start & 63)) };
    loop {
        let stops = (here[i] | opening(i)) & mask;
        if stops != 0 {
            let bit = if forward { stops.trailing_zeros() } else { 63 - stops.leading_zeros() } as i32;
            let stop = i as i32 * 64 + bit;
            let wall = here[i] >> bit & 1 == 1;
            let passes_goal = goal.filter(|&g| if forward { g > from && (g < stop || g == stop && !wall) } else { g < from && (g > stop || g == stop && !wall) });
            return passes_goal.or(if wall { None } else { Some(stop) });
        }
        mask = u64::MAX;
        i = if forward { i + 1 } else { i - 1 };
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fills_and_restores_across_words() {
        let mut a = Bits::new(200);
        a.fill(5, 60, 131);
        assert_eq!(a.ones(5).collect::<Vec<_>>(), (60..131).collect::<Vec<_>>());
        a.restore(&Bits::new(200), (64, 0, 128, 200));
        assert_eq!(a.ones(5).collect::<Vec<_>>(), (60..64).chain(128..131).collect::<Vec<_>>());
        assert_eq!(a.turned().turned(), a);
        assert!(a.is_filled(5, 128, 131) && a.is_filled(5, 60, 64) && !a.is_filled(5, 60, 65) && !a.is_filled(5, 100, 131));
    }

    #[test]
    fn parts_are_the_same_as_the_whole() {
        let mut a = Bits::new(200);
        (0..200).for_each(|z| a.fill(z, z / 2, z));
        for (left, top, size) in [(0, 0, 64), (64, 30, 128), (128, 150, 128), (256, 0, 64)] {
            let part = a.part(left, top, size);
            for (x, z) in (0..size).flat_map(|x| (0..size).map(move |z| (x, z))) {
                assert_eq!(part.get(x, z), a.get(x + left, z + top), "{x} {z}");
            }
        }
    }

    #[test]
    fn grows_in_all_directions() {
        let mut a = Bits::new(130);
        a.set(64, 64, true);
        a.grow(3);
        for z in 0..130 {
            for x in 0..130 {
                assert_eq!(a.get(x, z), (x - 64).abs() <= 3 && (z - 64).abs() <= 3, "{x} {z}");
            }
        }
    }

    #[test]
    fn growing_stays_on_the_map() {
        for size in [50, 64, 100] {
            let mut bits = Bits::new(size);
            bits.set(size - 1, size - 1, true);
            bits.grow(3);
            assert_eq!(bits.count(), 16);
            assert_eq!(bits.turned(), bits);
        }
    }
}
