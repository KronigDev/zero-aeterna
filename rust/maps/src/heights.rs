//! Shapes of whole landscapes: from pictures, from other maps and from random numbers.
use crate::constraint::ANYWHERE;
use crate::map::{Heights, RandomMap};
use crate::painter::FromHeights;
use crate::placer::Everywhere;
use crate::vector::{Number, Vec2, times, vec2};

impl Heights {
    pub fn new(side: usize, height: impl Fn(usize, usize) -> f64) -> Self {
        Self {
            side,
            values: (0..side * side).map(|i| height(i / side, i % side) as f32).collect(),
        }
    }

    fn set(&mut self, x: usize, y: usize, height: f64) {
        self.values[x * self.side + y] = height as f32;
    }

    /// A square part that begins at a corner.
    pub fn part(&self, corner: Vec2, side: usize) -> Self {
        Self::new(side, |x, y| self.at(corner.x as usize + x, corner.y as usize + y))
    }

    /// Every height is taken from a place that is moved by the offset; outside there is the lowest height.
    pub fn shifted(&self, offset: Vec2) -> Self {
        let lowest = self.range().0;
        let offset = offset.round();
        let inside = |v: f64| (0.0..self.side as f64).contains(&v);
        Self::new(self.side, |x, y| {
            let from = vec2(x, y) + offset;
            if inside(from.x) && inside(from.y) {
                self.at(from.x as usize, from.y as usize)
            } else {
                lowest
            }
        })
    }

    /// Stretches the heights to a new range.
    pub fn rescale(&mut self, min: impl Number, max: impl Number) {
        let (min, max) = (min.number(), max.number());
        let (lowest, highest) = self.range();
        for height in &mut self.values {
            *height = (min + (f64::from(*height) - lowest) / (highest - lowest) * (max - min)) as f32;
        }
    }

    /// Heights in the middle of the tiles.
    pub fn of_tiles(&self) -> Self {
        Self::new(self.side - 1, |x, y| {
            0.25 * (self.at(x, y) + self.at(x + 1, y) + self.at(x, y + 1) + self.at(x + 1, y + 1))
        })
    }

    /// How steep every tile is.
    pub fn steepness(&self) -> Self {
        Self::new(self.side - 1, |x, y| {
            let (here, right, up, both) = (self.at(x, y), self.at(x + 1, y), self.at(x, y + 1), self.at(x + 1, y + 1));
            vec2(0.5 * (right - here + (both - up)), 0.5 * (up - here + (both - right))).length()
        })
    }

    /// Rain takes earth from every height and carries it to the lower ones around.
    fn erode(&mut self, strength: f64) {
        let side = self.side;
        let next = |v: usize| (v + 1) % side;
        let last = |v: usize| (v + side - 1) % side;
        let before = self.clone();
        let slope_x = |x: usize, y: usize| before.at(next(x), y) - before.at(x, y);
        let slope_y = |x: usize, y: usize| before.at(x, next(y)) - before.at(x, y);
        for x in 0..side {
            for y in 0..side {
                let slopes = [-slope_x(x, y), -slope_y(x, y), slope_x(last(x), y), slope_y(x, last(y))];
                let sum: f64 = slopes.iter().fold(0.0, |sum, s| sum + s.max(0.0));
                let drain = slopes.map(|s| if s > 0.0 { (strength * s / sum).min(s) } else { 0.0 });
                self.set(x, y, self.at(x, y) - drain.iter().fold(0.0, |sum, d| sum + d));
                let around = [(next(x), y), (x, next(y)), (last(x), y), (x, last(y))];
                for ((x, y), drain) in around.into_iter().zip(drain) {
                    self.set(x, y, self.at(x, y) + drain);
                }
            }
        }
    }
}

/// One step of the diamond-square algorithm: a grid of twice the size with changes up to `offset`.
fn refine(coarse: &[Vec<f64>], vary: impl Fn(f64) -> f64) -> Vec<Vec<f64>> {
    let side = 2 * coarse.len() - 1;
    let last = side - 1;
    let mut fine = vec![vec![0.0; side]; side];
    for x in 0..side {
        for y in 0..side {
            if x % 2 == 0 && y % 2 == 0 {
                fine[x][y] = coarse[x / 2][y / 2];
            } else if x % 2 == 1 && y % 2 == 1 {
                let (a, b) = (&coarse[x / 2], &coarse[x / 2 + 1]);
                fine[x][y] = vary((a[y / 2] + b[y / 2] + a[y / 2 + 1] + b[y / 2 + 1]) / 4.0);
            }
        }
    }
    for x in 0..side {
        for y in (0..side).filter(|y| (x + y) % 2 == 1) {
            // The original leaves some neighbours out next to the right and top border.
            let inner = x > 0 && x + 1 < last && y > 0 && y + 1 < last;
            let average = if inner {
                (fine[x + 1][y] + fine[x][y + 1] + fine[x - 1][y] + fine[x][y - 1]) / 4.0
            } else if x < last && y > 0 && y < last {
                (fine[x + 1][y] + fine[x][y + 1] + fine[x][y - 1]) / 3.0
            } else if x > 0 && y > 0 && y < last {
                (fine[x][y + 1] + fine[x - 1][y] + fine[x][y - 1]) / 3.0
            } else if y < last {
                (fine[x + 1][y] + fine[x][y + 1] + fine[x - 1][y]) / 3.0
            } else {
                (fine[x + 1][y] + fine[x - 1][y] + fine[x][y - 1]) / 3.0
            };
            fine[x][y] = vary(average);
        }
    }
    fine
}

impl RandomMap<'_> {
    /// A grid of heights from zero to the largest 16-bit number out of a picture in the folder of the random maps.
    pub fn load_heights(&self, picture: &str) -> Heights {
        self.log(&format!("Loading heightmap {picture}"));
        let path = self.root.join("maps/random/heights").join(format!("{picture}.png"));
        read_picture(&path).unwrap_or_else(|e| {
            self.fail(format!("{}: {e}", path.display()));
            Heights::new(self.heights_side(), |_, _| 0.0)
        })
    }

    /// Give the whole map the shape of a picture. The heights are those of black and white on a map with 320 tiles per side.
    pub fn shape_from_picture(&self, picture: &str, black: impl Number, white: impl Number) {
        let heights = self.load_heights(picture);
        self.create_area(Everywhere, FromHeights::new(&heights).between(black, white), ANYWHERE);
    }

    /// Stretch the heights of the whole map to a new range.
    pub fn rescale_heights(&self, min: impl Number, max: impl Number) {
        let mut heights = self.heights();
        heights.rescale(min, max);
        self.set_heights(&heights);
    }

    /// A natural landscape that follows a coarse grid of heights. With a smoothness of one there are fewer small hills than with zero.
    pub fn shape_by_grid<const N: usize>(&self, min: impl Number, max: impl Number, grid: [[f64; N]; N], smoothness: f64) {
        self.log("Generating map using the diamond-square algorithm");
        let (min, range) = (min.number(), max.number() - min.number());
        let mut offset = range / 2.0;
        let mut grid = grid.map(Vec::from).to_vec();
        while grid.len() < self.heights_side() {
            grid = refine(&grid, |height| height + (height - min) / range * self.random.float(-offset, offset));
            offset /= libm::pow(2.0, smoothness);
        }
        let shift = (grid.len() - self.heights_side()) / 2;
        self.set_heights(&Heights::new(self.heights_side(), |x, y| grid[x + shift][y + shift]));
    }

    /// Let rain wash earth into the valleys.
    pub fn erode(&self, strength: f64) {
        let mut heights = self.heights();
        heights.erode(strength);
        self.set_heights(&heights);
    }

    /// The best of a thousand random sets of places for the players: all in a range of heights and far from each other.
    pub fn start_places_by_height(&self, min: f64, max: f64, border: f64) -> Vec<Vec2> {
        let coordinates = || times(self.size() - 2.0 * border).map(|i| border + i as f64);
        let usable = |place: &Vec2| {
            (min..=max).contains(&self.height(*place))
                && (!self.is_circular() || place.distance_to(self.center()) < self.size() / 2.0 - border)
        };
        let usable: Vec<Vec2> = coordinates()
            .flat_map(|x| coordinates().map(move |y| vec2(x, y)))
            .filter(usable)
            .collect();
        let mut best = (0.0, Vec::new());
        for _ in 0..if usable.is_empty() { 0 } else { 1000 } {
            let places: Vec<Vec2> = (0..self.player_count()).map(|_| *self.random.pick(&usable)).collect();
            let pairs = places
                .iter()
                .enumerate()
                .flat_map(|(i, a)| places[i + 1..].iter().map(move |b| a.distance_to(*b)));
            let closest = pairs.fold(f64::INFINITY, f64::min);
            if closest > best.0 {
                best = (closest, places);
            }
        }
        if best.1.is_empty() {
            self.fail("there is no room for the players".to_owned());
        }
        best.1
    }

    /// Random places in a range of heights that keep away from each other, from the border and from places with own distances.
    pub fn places_by_height(&self, min: f64, max: f64, avoid: &[(Vec2, f64)]) -> Vec<Vec2> {
        const APART: usize = 20;
        let side = self.heights_side();
        let radius = 0.5 * (side as f64 - 1.0);
        let usable = |place: &Vec2| {
            let height = self.height(*place);
            height > min && height < max && (!self.is_circular() || radius - place.distance_to(vec2(radius, radius)) >= APART as f64)
        };
        let all = (APART..side - APART).flat_map(|x| (APART..side - APART).map(move |y| vec2(x, y)));
        let usable: Vec<Vec2> = all.filter(usable).collect();
        let mut taken = avoid.to_vec();
        for _ in 0..if usable.is_empty() { 0 } else { 2 * self.side() } {
            let place = *self.random.pick(&usable);
            if taken
                .iter()
                .all(|(other, apart)| other.distance_to(place) > apart.max(APART as f64))
            {
                taken.push((place, APART as f64));
            }
        }
        taken.drain(avoid.len()..).map(|(place, _)| place).collect()
    }
}

/// Heights of a square grey picture, which has its first row at the top. With 16 bits the pixels are the heights themselves; with 8 bits there
/// is one height more than pixels per side.
fn read_picture(path: &std::path::Path) -> Result<Heights, String> {
    let file = std::fs::File::open(path).map_err(|e| e.to_string())?;
    let mut picture = png::Decoder::new(std::io::BufReader::new(file))
        .read_info()
        .map_err(|e| e.to_string())?;
    let mut pixels = vec![0; picture.output_buffer_size().ok_or("the picture is too large")?];
    let info = picture.next_frame(&mut pixels).map_err(|e| e.to_string())?;
    let side = info.width as usize;
    match (info.width == info.height, info.color_type, info.bit_depth) {
        (true, png::ColorType::Grayscale, png::BitDepth::Eight) => Ok(Heights::new(side + 1, |x, y| {
            256.0 * f64::from(pixels[(side - y).min(side - 1) * side + x.min(side - 1)])
        })),
        (true, png::ColorType::Grayscale, png::BitDepth::Sixteen) => Ok(Heights::new(side, |x, y| {
            let at = 2 * ((side - 1 - y) * side + x);
            f64::from(u16::from_be_bytes([pixels[at], pixels[at + 1]]))
        })),
        _ => Err("this has to be a square picture with 8 or 16 bits of grey".to_owned()),
    }
}
