//! Templates describe every kind of unit, building and object. They inherit from each other.
use crate::node::Node;
use std::fs;
use std::path::{Path, PathBuf};

pub struct Templates {
    root: PathBuf,
}

#[derive(Debug)]
pub struct Error(pub String);

impl std::fmt::Display for Error {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}
impl std::error::Error for Error {}

impl Templates {
    pub fn new(root: impl Into<PathBuf>) -> Self {
        Self { root: root.into() }
    }

    /// Names of all templates that describe a complete object.
    pub fn names(&self) -> Result<Vec<String>, Error> {
        let mut names = Vec::new();
        self.collect(&self.root, &mut names)?;
        names.retain(|n| !n.starts_with("special/filter/") && !n.starts_with("mixins/"));
        names.sort();
        Ok(names)
    }

    fn collect(&self, folder: &Path, names: &mut Vec<String>) -> Result<(), Error> {
        let failed = |e: std::io::Error| Error(format!("{}: {e}", folder.display()));
        for entry in fs::read_dir(folder).map_err(failed)? {
            let path = entry.map_err(failed)?.path();
            if path.is_dir() {
                self.collect(&path, names)?;
            } else if path.extension().is_some_and(|e| e == "xml") {
                let relative = path.strip_prefix(&self.root).expect("is inside the root").with_extension("");
                names.push(relative.to_string_lossy().replace('\\', "/"));
            }
        }
        Ok(())
    }

    /// The template with everything it inherits. `a|b` lays the filter or mixin `a` over `b`.
    pub fn load(&self, name: &str, warnings: &mut Vec<String>) -> Result<Node, Error> {
        let mut root = Node::default();
        self.layer(&mut root, name, 0, warnings)?;
        root.children.remove("Entity").ok_or_else(|| Error(format!("'{name}' does not contain an Entity")))
    }

    fn layer(&self, node: &mut Node, name: &str, depth: usize, warnings: &mut Vec<String>) -> Result<(), Error> {
        if depth > 100 {
            return Err(Error(format!("'{name}' inherits from itself")));
        }
        if let Some((over, base)) = name.split_once('|') {
            self.layer(node, base, depth + 1, warnings)?;
            return self.layer(node, over, depth + 1, warnings);
        }
        let path = ["special/filter", "mixins", ""].iter().map(|folder| self.root.join(folder).join(format!("{name}.xml"))).find(|p| p.is_file());
        let path = path.ok_or_else(|| Error(format!("there is no template '{name}'")))?;
        let text = fs::read_to_string(&path).map_err(|e| Error(format!("{}: {e}", path.display())))?;
        let xml = roxmltree::Document::parse(text.trim_start_matches('\u{feff}')).map_err(|e| Error(format!("{}: {e}", path.display())))?;
        if let Some(parent) = xml.root_element().attribute("parent").filter(|p| !p.is_empty()) {
            self.layer(node, parent, depth + 1, warnings)?;
        }
        let before = warnings.len();
        node.apply(xml.root_element(), warnings);
        warnings[before..].iter_mut().for_each(|w| *w = format!("{name}: {w}"));
        Ok(())
    }
}
