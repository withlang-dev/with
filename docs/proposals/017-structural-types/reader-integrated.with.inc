use std.time.Instant
var check_number: bool = true

fn read_batch(doc: &str, checked: bool, losses: i64, rounds: i64) -> i64:
    check_number = checked
    var exact: i64 = 0
    var floats: i64 = 0
    let start = Instant.now()
    for _ in 0..rounds:
        match from_json[Json](doc).unwrap():
            Json.Array(values) =>
                for item in values:
                    match item:
                        Json.Exact(_) => exact += 1
                        Json.Float(_) => floats += 1
                        _ => assert(false)
            _ => assert(false)
    let elapsed = start.elapsed().as_nanos()
    assert(exact + floats == 120000)
    assert(exact == (if checked: rounds * losses else: 0))
    elapsed

fn measure(row: &str, losses: i64, rows: i64 = 30):
    let text = "[" ++ (row ++ ",").repeat(rows - 1) ++ row ++ "]"
    let rounds = 15000 / rows
    var base = []
    var check = []
    read_batch(text, false, losses, rounds)
    read_batch(text, true, losses, rounds)
    for i in 0..11:
        if i % 2 == 0:
            base.push(read_batch(text, false, losses, rounds))
            check.push(read_batch(text, true, losses, rounds))
        else:
            check.push(read_batch(text, true, losses, rounds))
            base.push(read_batch(text, false, losses, rounds))
    base.sort()
    check.sort()
    print(f"{text.len()} bytes, 120000 numbers, median ns baseline {base[5]} checked {check[5]}")

fn main:
    measure("1.25,1.70,1.3125,1.41421356,1.23456789012345,1.1,1.988,1.00000001", 0)
    measure("1.25,1.70,1.3125,1.41421356,1.23456789012345,1.1,1.234567890123456,1.5000000000000001", 30)
    measure("1e20,1.25e-6,-0e0,5e-324,1e-4000,0.1,2.2250738585072014e-308,1e0", 300, 300)
    let cases = "0.1,0.10000000000000001,1.0000000000000001,1.234567890123456789012345"
    measure(cases ++ "," ++ cases, 120)
