use std::io::{self, Read};

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    dbg!(input.lines().count()); // debug output goes to stderr
    println!("not implemented"); // the answer goes to stdout
}
