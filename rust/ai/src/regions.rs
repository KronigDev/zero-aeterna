//! Connected areas of land and water, and how one gets from one to the other.
use crate::place::Place;
use std::collections::BTreeMap;
use std::sync::OnceLock;
use sim::bits::Bits;
use sim::fixed::{Fixed, Vec2};
use sim::ground::{Ground, Use};

/// Number of a region. 1 stands for places that nobody can reach.
pub type Region = u16;
pub const NOWHERE: Region = 1;
/// Width of the strip along the edge of the map that nobody can enter.
const EDGE: i32 = 12;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Sort {
    #[default]
    Unreachable,
    Land,
    Water,
}

#[derive(Default)]
pub struct Regions {
    pub size: i32,
    /// Region of every cell for people and for ships.
    pub land: Vec<Region>,
    pub sea: Vec<Region>,
    pub sorts: Vec<Sort>,
    /// Cells of every region.
    pub sizes: Vec<u32>,
    /// Neighbours: from land one gets only to water and back.
    pub links: Vec<Vec<Region>>,
    landings: OnceLock<BTreeMap<(Region, Region), Vec<u32>>>,
}

/// Whether a cell belongs to the strip along the edge of the map.
pub fn is_outside(ground: &Ground, x: i32, z: i32) -> bool {
    let size = ground.side();
    if ground.is_circular() {
        let (dx, dz) = (x * 2 + 1 - size, z * 2 + 1 - size);
        dx * dx + dz * dz >= (size - 2 * EDGE) * (size - 2 * EDGE)
    } else {
        x < EDGE || z < EDGE || x >= size - EDGE || z >= size - EDGE
    }
}

impl Regions {
    pub fn new(ground: &Ground) -> Self {
        let size = ground.side();
        let dry = ground.layer(Use::Terrain).natural();
        let mut shallow = Bits::new(size);
        for z in 0..size {
            for x in 0..size {
                let center = Vec2::new(Fixed::int(x) + Fixed::ONE / 2, Fixed::int(z) + Fixed::ONE / 2);
                if is_outside(ground, x, z) || ground.water() - ground.height(center) < Fixed::ONE {
                    shallow.set(x, z, true);
                }
            }
        }
        let cells = (size * size) as usize;
        let mut regions = Self { size, land: vec![0; cells], sea: vec![0; cells], sorts: vec![Sort::Unreachable; 2], sizes: vec![0; 2], links: vec![Vec::new(); 2], landings: OnceLock::new() };
        for cell in 0..cells as i32 {
            let (x, z) = (cell % size, cell / size);
            if regions.land[cell as usize] == 0 {
                if dry.get(x, z) { regions.land[cell as usize] = NOWHERE } else { regions.flood(cell, dry, Sort::Land) }
            }
            if regions.sea[cell as usize] == 0 {
                if shallow.get(x, z) { regions.sea[cell as usize] = NOWHERE } else { regions.flood(cell, &shallow, Sort::Water) }
            }
        }
        regions.connect();
        regions
    }

    /// Give everything that is connected with a cell the next number.
    fn flood(&mut self, start: i32, blocked: &Bits, sort: Sort) {
        let Ok(number) = Region::try_from(self.sorts.len()) else { return };
        let size = self.size;
        let map = if sort == Sort::Land { &mut self.land } else { &mut self.sea };
        let mut open = vec![start];
        map[start as usize] = number;
        let mut count = 0;
        while let Some(cell) = open.pop() {
            count += 1;
            let (x, z) = (cell % size, cell / size);
            for (nx, nz) in [(x - 1, z), (x + 1, z), (x, z - 1), (x, z + 1)] {
                if !blocked.get(nx, nz) && map[(nz * size + nx) as usize] == 0 {
                    map[(nz * size + nx) as usize] = number;
                    open.push(nz * size + nx);
                }
            }
        }
        self.sorts.push(sort);
        self.sizes.push(count);
        self.links.push(Vec::new());
    }

    fn connect(&mut self) {
        let size = self.size as usize;
        let mut link = |from: Region, to: Region| {
            if from > NOWHERE && to > NOWHERE && !self.links[from as usize].contains(&to) {
                self.links[from as usize].push(to);
            }
        };
        for x in 0..size - 1 {
            for z in 0..size - 1 {
                let here = z * size + x;
                for beside in [here + 1, here + size] {
                    link(self.land[here], self.sea[beside]);
                    link(self.sea[here], self.land[beside]);
                }
                link(self.sea[here], self.land[here]);
            }
        }
    }

    pub fn cell(&self, place: Place) -> usize {
        let limit = |v: f64| (v as i32).clamp(0, self.size - 1) as usize;
        limit(place.z) * self.size as usize + limit(place.x)
    }

    /// Region of a place for ships.
    pub fn sea_at(&self, place: Place) -> Region {
        self.sea[self.cell(place)]
    }

    /// Region of a place for people. Whoever stands beside passable land belongs to it.
    pub fn land_at(&self, place: Place) -> Region {
        let cell = self.cell(place);
        if self.land[cell] != NOWHERE {
            return self.land[cell];
        }
        let (x, z) = (cell as i32 % self.size, cell as i32 / self.size);
        let around = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)];
        let inside = around.iter().map(|(dx, dz)| (x + dx, z + dz)).filter(|(x, z)| (0..self.size).contains(x) && (0..self.size).contains(z));
        inside.map(|(x, z)| self.land[(z * self.size + x) as usize]).find(|r| *r != NOWHERE).unwrap_or(NOWHERE)
    }

    /// All regions of land and water.
    pub fn all(&self) -> std::ops::Range<Region> {
        2..self.sorts.len() as Region
    }

    pub fn sort(&self, region: Region) -> Sort {
        self.sorts.get(region as usize).copied().unwrap_or_default()
    }

    pub fn size_of(&self, region: Region) -> u32 {
        self.sizes.get(region as usize).copied().unwrap_or(0)
    }

    pub fn links_of(&self, region: Region) -> &[Region] {
        self.links.get(region as usize).map_or(&[], Vec::as_slice)
    }

    /// Regions on the shortest way from one to another, both included.
    pub fn way(&self, from: Region, to: Region) -> Option<Vec<Region>> {
        if from == to {
            return Some(vec![from]);
        }
        let mut before: Vec<Region> = vec![0; self.sorts.len()];
        let mut open = std::collections::VecDeque::from([from]);
        while let Some(last) = open.pop_front() {
            for &next in self.links_of(last) {
                if next == from || before[next as usize] != 0 {
                    continue;
                }
                before[next as usize] = last;
                if next == to {
                    let mut way = vec![to];
                    while way[0] != from {
                        way.insert(0, before[way[0] as usize]);
                    }
                    return Some(way);
                }
                open.push_back(next);
            }
        }
        None
    }

    /// Cells where people can get from land to a ship and back.
    pub fn landings(&self, land: Region, sea: Region) -> &[u32] {
        self.landings.get_or_init(|| self.find_landings()).get(&(land, sea)).map_or(&[], Vec::as_slice)
    }

    fn find_landings(&self) -> BTreeMap<(Region, Region), Vec<u32>> {
        let size = self.size as usize;
        let is_shared = |cell: usize| self.land[cell] > NOWHERE && self.sea[cell] > NOWHERE;
        let mut landings: BTreeMap<(Region, Region), Vec<u32>> = BTreeMap::new();
        for cell in (0..size * size).filter(|cell| is_shared(*cell)) {
            landings.entry((self.land[cell], self.sea[cell])).or_default().push(cell as u32);
        }
        // Places with enough room around are better.
        for cells in landings.values_mut() {
            let has = |cell: u32| cells.binary_search(&cell).is_ok();
            let width = size as u32;
            let around: Vec<usize> = cells.iter().map(|c| [c.wrapping_sub(1), c + 1, c + width, c.wrapping_sub(width)].into_iter().filter(|c| has(*c)).count()).collect();
            let least = around.iter().copied().max().unwrap_or(0).min(2);
            let mut counts = around.into_iter();
            cells.retain(|_| counts.next().is_some_and(|count| count >= least));
        }
        landings
    }

    /// The water between two different pieces of land, if a single one is enough.
    pub fn sea_between(&self, first: Region, second: Region) -> Option<Region> {
        self.way(first, second).filter(|way| way.len() == 3 && self.sort(way[1]) == Sort::Water).map(|way| way[1])
    }
}
