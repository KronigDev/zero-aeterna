//! A tree of named values, built from layers of XML that extend and change each other.
use crate::decimal;
use roxmltree::Node as Xml;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Node {
    pub text: String,
    /// Child elements by name; attributes are stored as `@name`.
    pub children: BTreeMap<String, Node>,
}

impl Node {
    /// Value at a path such as `Attack/Melee/Damage/Hack`.
    pub fn get(&self, path: &str) -> Option<&Node> {
        path.split('/').try_fold(self, |node, name| node.children.get(name))
    }

    pub fn text_at(&self, path: &str) -> Option<&str> {
        self.get(path).map(|n| n.text.as_str())
    }

    /// Value at a path; everything missing on the way is created.
    pub fn make(&mut self, path: &str) -> &mut Node {
        path.split('/').fold(self, |node, name| node.children.entry(name.to_owned()).or_default())
    }

    /// 16.16 fixed-point value of the text.
    pub fn number(&self) -> i32 {
        decimal::parse(&self.text)
    }

    pub fn tokens(&self) -> impl Iterator<Item = &str> {
        self.text.split_ascii_whitespace()
    }

    /// Lay an XML element over this node. Problems with the data are added to `warnings`.
    ///
    /// Special attributes: `disable` removes the inherited element, `replace` starts it afresh, `merge` only applies
    /// if it was inherited, `filtered` keeps only the children named here, `op` calculates with the inherited number
    /// and `datatype="tokens"` adds to or removes from the inherited list of words.
    pub fn apply(&mut self, xml: Xml, warnings: &mut Vec<String>) {
        let name = xml.tag_name().name();
        let text = own_text(xml);
        if xml.has_attribute("disable") {
            self.children.remove(name);
            return;
        }
        let replacing = xml.has_attribute("replace");
        if replacing {
            self.children.remove(name);
        }
        let merging = xml.has_attribute("merge");
        if merging && !self.children.contains_key(name) {
            return;
        }
        let node = self.children.entry(name.to_owned()).or_default();
        let is_list = xml.attribute("datatype") == Some("tokens");
        if is_list {
            node.text = merge_tokens(&node.text, &text, name, warnings);
        }
        if let Some(op) = xml.attribute("op") {
            let (old, change) = (node.number(), decimal::parse(&text));
            let product = ((i64::from(old) * i64::from(change)) >> 16) as i32;
            node.text = decimal::format(match op {
                "add" => old.wrapping_add(change),
                "mul" => product,
                "mul_round" => (product.wrapping_add(1 << 15) >> 16) << 16,
                _ => {
                    warnings.push(format!("unknown calculation '{op}' for '{name}'"));
                    old
                }
            });
        } else if !is_list && !merging {
            node.text = text;
        }

        let filtering = xml.has_attribute("filtered");
        let mut kept = BTreeMap::new();
        for child in xml.children().filter(Xml::is_element) {
            node.apply(child, warnings);
            if filtering && let Some(value) = node.children.remove(child.tag_name().name()) {
                kept.insert(child.tag_name().name().to_owned(), value);
            }
        }
        if filtering {
            node.children = kept;
        }
        for attribute in xml.attributes().filter(|a| !matches!(a.name(), "replace" | "op" | "merge" | "filtered")) {
            node.children.entry(format!("@{}", attribute.name())).or_default().text = attribute.value().to_owned();
        }
    }
}

/// Text directly inside the element, without that of its children.
fn own_text(xml: Xml) -> String {
    let text: String = xml.children().filter(Xml::is_text).filter_map(|t| t.text()).collect();
    text.trim_matches([' ', '\t', '\r', '\n']).to_owned()
}

fn merge_tokens(old: &str, new: &str, name: &str, warnings: &mut Vec<String>) -> String {
    let inherited: Vec<&str> = old.split_ascii_whitespace().collect();
    let mut tokens = inherited.clone();
    for token in new.split_ascii_whitespace() {
        if let Some(removed) = token.strip_prefix('-') {
            match tokens.iter().position(|t| *t == removed) {
                Some(i) => drop(tokens.remove(i)),
                None => warnings.push(format!("'{removed}' cannot be removed from '{name}': not in the list")),
            }
        } else if !inherited.contains(&token) {
            tokens.push(token);
        }
    }
    tokens.join(" ")
}

#[cfg(test)]
mod tests {
    use super::*;

    fn layers(xmls: &[&str]) -> Node {
        let mut root = Node::default();
        for xml in xmls {
            let mut warnings = Vec::new();
            root.apply(roxmltree::Document::parse(xml).unwrap().root_element(), &mut warnings);
            assert_eq!(warnings, Vec::<String>::new());
        }
        root.children.remove("E").unwrap()
    }

    #[test]
    fn calculates_with_inherited_numbers() {
        let n = layers(&["<E><A>10</A><B>10</B><C>5</C></E>", r#"<E><A op="add">2.5</A><B op="mul">0.5</B><C op="mul_round">1.5</C></E>"#]);
        assert_eq!((n.text_at("A"), n.text_at("B"), n.text_at("C")), (Some("12.5"), Some("5"), Some("8")));
    }

    #[test]
    fn extends_lists_of_words() {
        let n = layers(&[r#"<E><L datatype="tokens">a b c</L></E>"#, r#"<E><L datatype="tokens">-b d a</L></E>"#]);
        assert_eq!(n.text_at("L"), Some("a c d"));
    }

    #[test]
    fn removes_replaces_and_filters() {
        let base = "<E><A><X>1</X><Y>2</Y></A><B>1</B><C><X>1</X></C></E>";
        let n = layers(&[base, r#"<E><A replace=""><Z>3</Z></A><B disable=""/><D merge=""><X>9</X></D></E>"#]);
        assert!(n.get("A/X").is_none() && n.get("B").is_none() && n.get("D").is_none());
        assert_eq!((n.text_at("A/Z"), n.text_at("C/X")), (Some("3"), Some("1")));
        let n = layers(&[base, r#"<E filtered=""><A merge=""/></E>"#]);
        assert_eq!(n.children.keys().collect::<Vec<_>>(), ["A"]);
    }
}
