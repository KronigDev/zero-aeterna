//! Light, water, fog and colours of the finished map, with the names that map files use.
use crate::map::{RandomMap, SEA_LEVEL};
use crate::vector::Number;
use data::node::Node;
use serde_json::Value;

/// Values by path, such as `Water/WaterBody/Height`.
pub struct Environment(Node);

impl Default for Environment {
    fn default() -> Self {
        let mut environment = Self(Node::default());
        environment.set_text("SkySet", "default");
        environment.set_color("SunColor", [1.03162, 0.99521, 0.865752]);
        environment.set_number("SunElevation/@angle", 0.7);
        environment.set_number("SunRotation/@angle", -0.909);
        environment.set_color("AmbientColor", [0.364706, 0.376471, 0.419608]);
        environment.set_text("Water/WaterBody/Type", "ocean");
        environment.set_color("Water/WaterBody/Color", [0.3, 0.35, 0.7]);
        environment.set_color("Water/WaterBody/Tint", [0.28, 0.3, 0.59]);
        environment.set_number("Water/WaterBody/Height", SEA_LEVEL - 0.1);
        environment.set_number("Water/WaterBody/Waviness", 8.0);
        environment.set_number("Water/WaterBody/Murkiness", 0.45);
        environment.set_number("Water/WaterBody/WindAngle", 0.0);
        environment.set_number("Fog/FogFactor", 0.0);
        environment.set_number("Fog/FogThickness", 0.5);
        environment.set_color("Fog/FogColor", [0.8; 3]);
        environment.set_number("Postproc/Brightness", 0.0);
        environment.set_number("Postproc/Contrast", 1.0);
        environment.set_number("Postproc/Saturation", 1.0);
        environment.set_number("Postproc/Bloom", 0.2);
        environment.set_text("Postproc/PostEffect", "default");
        environment
    }
}

impl Environment {
    fn set_text(&mut self, path: &str, text: &str) {
        self.0.make(path).text = text.to_owned();
    }

    fn set_number(&mut self, path: &str, value: f64) {
        self.set_text(path, &value.to_string());
    }

    fn set_color(&mut self, path: &str, color: [f64; 3]) {
        for (name, value) in ["@r", "@g", "@b"].iter().zip(color) {
            self.set_number(&format!("{path}/{name}"), value);
        }
    }

    /// Lay the values of a biome file over these.
    pub fn apply(&mut self, path: &str, values: &Value) {
        match values {
            Value::Object(parts) => {
                for (name, value) in parts {
                    let name = match name.as_str() {
                        "r" | "g" | "b" => format!("@{name}"),
                        "a" => continue,
                        "PostprocEffect" => "PostEffect".to_owned(),
                        "SunElevation" | "SunRotation" => format!("{name}/@angle"),
                        _ => name.clone(),
                    };
                    self.apply(&if path.is_empty() { name } else { format!("{path}/{name}") }, value);
                }
            }
            Value::String(text) => self.set_text(path, text),
            other => self.set_text(path, &other.to_string()),
        }
    }

    pub fn text(&self, path: &str) -> Option<&str> {
        self.0.text_at(path)
    }

    pub fn finished(&self) -> Node {
        self.0.clone()
    }
}

/// Where the camera is if there is nothing to look at.
pub fn camera() -> Node {
    let mut camera = Node::default();
    for (path, value) in [
        ("Position/@x", "256"),
        ("Position/@y", "150"),
        ("Position/@z", "256"),
        ("Rotation/@angle", "0"),
        ("Declination/@angle", "0.523599"),
    ] {
        camera.make(path).text = value.to_owned();
    }
    camera
}

/// Setters of single numbers.
macro_rules! numbers {
    ($($(#[$about:meta])* $name:ident $path:literal $value:ident $formula:expr;)*) => {
        $($(#[$about])* pub fn $name(&self, value: impl Number) {
            let $value = value.number();
            self.environment.borrow_mut().set_number($path, $formula);
        })*
    };
}

/// Setters of colours with red, green and blue from zero to one.
macro_rules! colors {
    ($($name:ident $path:literal;)*) => {
        $(pub fn $name(&self, red: impl Number, green: impl Number, blue: impl Number) {
            self.environment.borrow_mut().set_color($path, [red.number(), green.number(), blue.number()]);
        })*
    };
}

impl RandomMap<'_> {
    colors! {
        set_sun_color "SunColor";
        set_ambient_color "AmbientColor";
        set_water_color "Water/WaterBody/Color";
        set_water_tint "Water/WaterBody/Tint";
        set_fog_color "Fog/FogColor";
    }

    numbers! {
        set_sun_elevation "SunElevation/@angle" v v;
        set_sun_rotation "SunRotation/@angle" v v;
        /// Height of the water in the finished map, where scripts have their sea level at 20.
        set_water_height "Water/WaterBody/Height" v v;
        set_water_waviness "Water/WaterBody/Waviness" v v;
        set_water_murkiness "Water/WaterBody/Murkiness" v v;
        set_wind_angle "Water/WaterBody/WindAngle" v v;
        set_fog_factor "Fog/FogFactor" v v / 100.0;
        set_fog_thickness "Fog/FogThickness" v v;
        /// From zero to one, a half changes nothing.
        set_brightness "Postproc/Brightness" v v - 0.5;
        /// From zero to one, a half changes nothing.
        set_contrast "Postproc/Contrast" v v + 0.5;
        /// From zero to one, a half changes nothing.
        set_saturation "Postproc/Saturation" v v * 2.0;
        /// Glow of bright places from one for none to zero for the most.
        set_bloom "Postproc/Bloom" v (1.0 - v) * 0.2;
    }

    pub fn set_sky(&self, name: &str) {
        self.environment.borrow_mut().set_text("SkySet", name);
    }

    pub fn set_water_type(&self, name: &str) {
        self.environment.borrow_mut().set_text("Water/WaterBody/Type", name);
    }

    pub fn set_effect(&self, name: &str) {
        self.environment.borrow_mut().set_text("Postproc/PostEffect", name);
    }
}
