#![forbid(unsafe_code)]

use std::collections::BTreeMap;

use crate::json::JsonValue;

pub mod json {
    use std::collections::BTreeMap;

    #[derive(Debug, Clone, PartialEq)]
    pub enum JsonValue {
        Null,
        Bool(bool),
        Int(i64),
        Float(f64),
        Str(String),
        Array(Vec<JsonValue>),
        Object(BTreeMap<String, JsonValue>),
    }

    impl JsonValue {
        pub fn as_str(&self) -> Option<&str> {
            match self {
                JsonValue::Str(s) => Some(s.as_str()),
                _ => None,
            }
        }

        pub fn as_bool(&self) -> Option<bool> {
            match self {
                JsonValue::Bool(b) => Some(*b),
                _ => None,
            }
        }

        pub fn as_f64(&self) -> Option<f64> {
            match self {
                JsonValue::Float(f) => Some(*f),
                JsonValue::Int(i) => Some(*i as f64),
                _ => None,
            }
        }

        pub fn as_i64(&self) -> Option<i64> {
            match self {
                JsonValue::Int(i) => Some(*i),
                JsonValue::Float(f) if f.is_finite() && f.fract() == 0.0 => Some(*f as i64),
                _ => None,
            }
        }

        pub fn as_array(&self) -> Option<&[JsonValue]> {
            match self {
                JsonValue::Array(a) => Some(a.as_slice()),
                _ => None,
            }
        }

        pub fn as_object(&self) -> Option<&BTreeMap<String, JsonValue>> {
            match self {
                JsonValue::Object(m) => Some(m),
                _ => None,
            }
        }

        pub fn to_json_string(&self) -> String {
            let mut out = String::new();
            self.write_json(&mut out);
            out
        }

        fn write_json(&self, out: &mut String) {
            match self {
                JsonValue::Null => out.push_str("null"),
                JsonValue::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
                JsonValue::Int(i) => out.push_str(&format!("{i}")),
                JsonValue::Float(n) => {
                    if !n.is_finite() {
                        out.push_str("null");
                    } else if *n == 0.0 {
                        out.push_str("0.0");
                    } else {
                        let s = format!("{n}");
                        out.push_str(&s);
                        if !s.contains('.') && !s.contains('e') && !s.contains('E') {
                            out.push_str(".0");
                        }
                    }
                }
                JsonValue::Str(s) => write_escaped_str(s, out),
                JsonValue::Array(arr) => {
                    out.push('[');
                    for (i, item) in arr.iter().enumerate() {
                        if i > 0 {
                            out.push(',');
                        }
                        item.write_json(out);
                    }
                    out.push(']');
                }
                JsonValue::Object(map) => {
                    out.push('{');
                    for (i, (k, v)) in map.iter().enumerate() {
                        if i > 0 {
                            out.push(',');
                        }
                        write_escaped_str(k, out);
                        out.push(':');
                        v.write_json(out);
                    }
                    out.push('}');
                }
            }
        }
    }

    fn write_escaped_str(s: &str, out: &mut String) {
        out.push('"');
        for ch in s.chars() {
            match ch {
                '"' => out.push_str("\\\""),
                '\\' => out.push_str("\\\\"),
                '\x08' => out.push_str("\\b"),
                '\x0c' => out.push_str("\\f"),
                '\n' => out.push_str("\\n"),
                '\r' => out.push_str("\\r"),
                '\t' => out.push_str("\\t"),
                c if (c as u32) < 0x20 => {
                    out.push_str(&format!("\\u{:04x}", c as u32));
                }
                c => out.push(c),
            }
        }
        out.push('"');
    }

    pub fn parse_json(input: &str) -> Result<JsonValue, String> {
        let mut parser = Parser {
            bytes: input.as_bytes(),
            pos: 0,
        };
        let val = parser.parse_value()?;
        parser.skip_ws();
        if parser.pos != parser.bytes.len() {
            return Err("Trailing characters after JSON value".to_string());
        }
        Ok(val)
    }

    struct Parser<'a> {
        bytes: &'a [u8],
        pos: usize,
    }

    impl<'a> Parser<'a> {
        fn skip_ws(&mut self) {
            while self.pos < self.bytes.len() && self.bytes[self.pos].is_ascii_whitespace() {
                self.pos += 1;
            }
        }

        fn peek(&self) -> Option<u8> {
            self.bytes.get(self.pos).copied()
        }

        fn parse_value(&mut self) -> Result<JsonValue, String> {
            self.skip_ws();
            match self.peek() {
                Some(b'n') => self.parse_null(),
                Some(b't') | Some(b'f') => self.parse_bool(),
                Some(b'"') => self.parse_string().map(JsonValue::Str),
                Some(b'[') => self.parse_array(),
                Some(b'{') => self.parse_object(),
                Some(b'-') | Some(b'0'..=b'9') => self.parse_number(),
                _ => Err("Unexpected token in JSON".to_string()),
            }
        }

        fn parse_null(&mut self) -> Result<JsonValue, String> {
            if self.bytes[self.pos..].starts_with(b"null") {
                self.pos += 4;
                Ok(JsonValue::Null)
            } else {
                Err("Invalid null".to_string())
            }
        }

        fn parse_bool(&mut self) -> Result<JsonValue, String> {
            if self.bytes[self.pos..].starts_with(b"true") {
                self.pos += 4;
                Ok(JsonValue::Bool(true))
            } else if self.bytes[self.pos..].starts_with(b"false") {
                self.pos += 5;
                Ok(JsonValue::Bool(false))
            } else {
                Err("Invalid bool".to_string())
            }
        }

        fn parse_number(&mut self) -> Result<JsonValue, String> {
            let start = self.pos;
            if self.peek() == Some(b'-') {
                self.pos += 1;
            }
            let mut is_float = false;
            while let Some(b) = self.peek() {
                if b.is_ascii_digit() {
                    self.pos += 1;
                } else if matches!(b, b'.' | b'e' | b'E') {
                    is_float = true;
                    self.pos += 1;
                } else if matches!(b, b'+' | b'-') && self.pos > start {
                    let prev = self.bytes[self.pos - 1];
                    if matches!(prev, b'e' | b'E') {
                        self.pos += 1;
                    } else {
                        break;
                    }
                } else {
                    break;
                }
            }
            let s = std::str::from_utf8(&self.bytes[start..self.pos]).map_err(|e| e.to_string())?;
            if !is_float {
                if let Ok(i) = s.parse::<i64>() {
                    return Ok(JsonValue::Int(i));
                }
            }
            let n: f64 = s.parse().map_err(|_| format!("Invalid number: {s}"))?;
            if !n.is_finite() {
                return Err(format!("Non-finite number: {s}"));
            }
            Ok(JsonValue::Float(n))
        }

        fn read_hex4(&mut self) -> Result<u16, String> {
            if self.pos + 4 > self.bytes.len() {
                return Err("Invalid \\u escape".to_string());
            }
            let hex = std::str::from_utf8(&self.bytes[self.pos..self.pos + 4])
                .map_err(|e| e.to_string())?;
            let code = u16::from_str_radix(hex, 16).map_err(|e| e.to_string())?;
            self.pos += 4;
            Ok(code)
        }

        fn parse_string(&mut self) -> Result<String, String> {
            if self.peek() != Some(b'"') {
                return Err("Expected '\"'".to_string());
            }
            self.pos += 1;
            let mut out = String::new();
            while self.pos < self.bytes.len() {
                let b = self.bytes[self.pos];
                self.pos += 1;
                if b == b'"' {
                    return Ok(out);
                }
                if b == b'\\' {
                    if self.pos >= self.bytes.len() {
                        return Err("Unterminated escape".to_string());
                    }
                    let esc = self.bytes[self.pos];
                    self.pos += 1;
                    match esc {
                        b'"' => out.push('"'),
                        b'\\' => out.push('\\'),
                        b'/' => out.push('/'),
                        b'b' => out.push('\x08'),
                        b'f' => out.push('\x0c'),
                        b'n' => out.push('\n'),
                        b'r' => out.push('\r'),
                        b't' => out.push('\t'),
                        b'u' => {
                            let code = self.read_hex4()?;
                            if (0xD800..=0xDBFF).contains(&code) {
                                if self.bytes[self.pos..].starts_with(b"\\u") {
                                    self.pos += 2;
                                    let low = self.read_hex4()?;
                                    if !(0xDC00..=0xDFFF).contains(&low) {
                                        return Err("Invalid UTF-16 surrogate pair".to_string());
                                    }
                                    let combined = 0x10000
                                        + (((code as u32 - 0xD800) << 10)
                                            | (low as u32 - 0xDC00));
                                    let ch = char::from_u32(combined)
                                        .ok_or_else(|| "Invalid Unicode scalar".to_string())?;
                                    out.push(ch);
                                } else {
                                    return Err("Unpaired high surrogate".to_string());
                                }
                            } else {
                                let ch = char::from_u32(code as u32)
                                    .ok_or_else(|| "Invalid Unicode scalar".to_string())?;
                                out.push(ch);
                            }
                        }
                        _ => return Err("Unsupported escape".to_string()),
                    }
                } else {
                    let start = self.pos - 1;
                    while self.pos < self.bytes.len() && self.bytes[self.pos] >= 0x80 {
                        self.pos += 1;
                    }
                    let slice = std::str::from_utf8(&self.bytes[start..self.pos])
                        .map_err(|e| e.to_string())?;
                    out.push_str(slice);
                }
            }
            Err("Unterminated string".to_string())
        }

        fn parse_array(&mut self) -> Result<JsonValue, String> {
            self.pos += 1;
            let mut items = Vec::new();
            self.skip_ws();
            if self.peek() == Some(b']') {
                self.pos += 1;
                return Ok(JsonValue::Array(items));
            }
            loop {
                items.push(self.parse_value()?);
                self.skip_ws();
                match self.peek() {
                    Some(b',') => self.pos += 1,
                    Some(b']') => {
                        self.pos += 1;
                        return Ok(JsonValue::Array(items));
                    }
                    _ => return Err("Expected ',' or ']'".to_string()),
                }
            }
        }

        fn parse_object(&mut self) -> Result<JsonValue, String> {
            self.pos += 1;
            let mut map = BTreeMap::new();
            self.skip_ws();
            if self.peek() == Some(b'}') {
                self.pos += 1;
                return Ok(JsonValue::Object(map));
            }
            loop {
                self.skip_ws();
                let key = self.parse_string()?;
                self.skip_ws();
                if self.peek() != Some(b':') {
                    return Err("Expected ':'".to_string());
                }
                self.pos += 1;
                let val = self.parse_value()?;
                map.insert(key, val);
                self.skip_ws();
                match self.peek() {
                    Some(b',') => self.pos += 1,
                    Some(b'}') => {
                        self.pos += 1;
                        return Ok(JsonValue::Object(map));
                    }
                    _ => return Err("Expected ',' or '}'".to_string()),
                }
            }
        }
    }
}

fn round4(value: f64) -> f64 {
    let scale = 10_000.0;
    let scaled = value.abs() * scale;
    let rounded = (scaled + 0.5).floor() / scale;
    if rounded == 0.0 {
        0.0
    } else if value < 0.0 {
        -rounded
    } else {
        rounded
    }
}

fn splitmix64(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9e37_79b9_7f4a_7c15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
    z ^ (z >> 31)
}

pub fn handle_generate_chaos_schedule(
    payload: &BTreeMap<String, JsonValue>,
) -> Result<JsonValue, String> {
    let tests_arr = payload
        .get("test_ids")
        .and_then(|v| v.as_array())
        .ok_or_else(|| "test_ids must be a JSON array".to_string())?;
    let rounds = payload
        .get("rounds")
        .and_then(|v| v.as_i64())
        .unwrap_or(5)
        .clamp(1, 200) as usize;
    let seed = payload
        .get("seed")
        .and_then(|v| v.as_i64())
        .unwrap_or(42) as u64;

    let mut base_tests = Vec::new();
    for item in tests_arr {
        if let Some(s) = item.as_str() {
            let t = s.trim().to_string();
            if !t.is_empty() {
                base_tests.push(t);
            }
        }
    }

    let mut state = seed;
    let mut schedule = Vec::with_capacity(rounds);
    for round_idx in 0..rounds {
        let mut order = base_tests.clone();
        if order.len() > 1 {
            for i in (1..order.len()).rev() {
                let r = splitmix64(&mut state) as usize;
                let j = r % (i + 1);
                order.swap(i, j);
            }
        }
        let rng_seed = (splitmix64(&mut state) & 0x7fff_ffff) as i64;
        let jitter_ms = (splitmix64(&mut state) % 25) as i64;
        let fault_slot = if order.is_empty() {
            -1_i64
        } else {
            (splitmix64(&mut state) as usize % order.len()) as i64
        };
        let mut entry = BTreeMap::new();
        entry.insert("round".to_string(), JsonValue::Int((round_idx + 1) as i64));
        entry.insert("rng_seed".to_string(), JsonValue::Int(rng_seed));
        entry.insert("clock_jitter_ms".to_string(), JsonValue::Int(jitter_ms));
        entry.insert("memento_mori_fault_index".to_string(), JsonValue::Int(fault_slot));
        entry.insert(
            "order".to_string(),
            JsonValue::Array(order.into_iter().map(JsonValue::Str).collect()),
        );
        schedule.push(JsonValue::Object(entry));
    }

    let mut res = BTreeMap::new();
    res.insert("seed".to_string(), JsonValue::Int(seed as i64));
    res.insert("rounds".to_string(), JsonValue::Int(rounds as i64));
    res.insert("test_count".to_string(), JsonValue::Int(base_tests.len() as i64));
    res.insert("schedule".to_string(), JsonValue::Array(schedule));
    Ok(JsonValue::Object(res))
}

pub fn handle_analyze_flake_outcomes(
    payload: &BTreeMap<String, JsonValue>,
) -> Result<JsonValue, String> {
    let runs = payload
        .get("runs")
        .and_then(|v| v.as_array())
        .ok_or_else(|| "runs must be a JSON array".to_string())?;

    #[derive(Default)]
    struct Stats {
        total: usize,
        passed: usize,
        fail_orders: Vec<i64>,
        pass_orders: Vec<i64>,
        fail_jitters: Vec<f64>,
        pass_jitters: Vec<f64>,
    }

    let mut by_test: BTreeMap<String, Stats> = BTreeMap::new();
    for item in runs {
        let obj = item
            .as_object()
            .ok_or_else(|| "Each run record must be an object".to_string())?;
        let tid = obj
            .get("test_id")
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .trim()
            .to_string();
        if tid.is_empty() {
            continue;
        }
        let passed = obj.get("passed").and_then(|v| v.as_bool()).unwrap_or(false);
        let order_idx = obj.get("order_index").and_then(|v| v.as_i64()).unwrap_or(0);
        let jitter_ms = obj.get("jitter_ms").and_then(|v| v.as_f64()).unwrap_or(0.0);

        let st = by_test.entry(tid).or_default();
        st.total += 1;
        if passed {
            st.passed += 1;
            st.pass_orders.push(order_idx);
            st.pass_jitters.push(jitter_ms);
        } else {
            st.fail_orders.push(order_idx);
            st.fail_jitters.push(jitter_ms);
        }
    }

    let z = 1.96_f64;
    let mut reports = Vec::new();
    let mut flaky_count = 0_i64;
    for (tid, st) in &by_test {
        let n = st.total as f64;
        let p = (st.passed as f64) / n;
        let denom = 1.0 + (z * z) / n;
        let center = (p + (z * z) / (2.0 * n)) / denom;
        let half = (z * ((p * (1.0 - p) + (z * z) / (4.0 * n)) / n).sqrt()) / denom;
        let ci_lo = (center - half).clamp(0.0, 1.0);
        let ci_hi = (center + half).clamp(0.0, 1.0);

        let classification = if st.passed == st.total {
            "deterministic_pass"
        } else if st.passed == 0 {
            "deterministic_fail"
        } else {
            flaky_count += 1;
            let avg_fail_ord = st.fail_orders.iter().sum::<i64>() as f64 / (st.fail_orders.len() as f64);
            let avg_pass_ord = st.pass_orders.iter().sum::<i64>() as f64 / (st.pass_orders.len() as f64);
            let avg_fail_jit = st.fail_jitters.iter().sum::<f64>() / (st.fail_jitters.len() as f64);
            let avg_pass_jit = st.pass_jitters.iter().sum::<f64>() / (st.pass_jitters.len() as f64);
            if (avg_fail_ord - avg_pass_ord).abs() >= 1.5 {
                "order_dependent_state_leak"
            } else if (avg_fail_jit - avg_pass_jit).abs() >= 5.0 {
                "timing_sensitive_race"
            } else {
                "intermittent_heisenbug"
            }
        };

        let mut rep = BTreeMap::new();
        rep.insert("test_id".to_string(), JsonValue::Str(tid.clone()));
        rep.insert("total_runs".to_string(), JsonValue::Int(st.total as i64));
        rep.insert("passed_runs".to_string(), JsonValue::Int(st.passed as i64));
        rep.insert("pass_rate".to_string(), JsonValue::Float(round4(p)));
        rep.insert("wilson_ci95_low".to_string(), JsonValue::Float(round4(ci_lo)));
        rep.insert("wilson_ci95_high".to_string(), JsonValue::Float(round4(ci_hi)));
        rep.insert(
            "classification".to_string(),
            JsonValue::Str(classification.to_string()),
        );
        reports.push(JsonValue::Object(rep));
    }

    let mut res = BTreeMap::new();
    res.insert("test_count".to_string(), JsonValue::Int(reports.len() as i64));
    res.insert("flaky_count".to_string(), JsonValue::Int(flaky_count));
    res.insert("reports".to_string(), JsonValue::Array(reports));
    Ok(JsonValue::Object(res))
}

pub fn ok_response(result: JsonValue) -> JsonValue {
    let mut map = BTreeMap::new();
    map.insert("ok".to_string(), JsonValue::Bool(true));
    map.insert("result".to_string(), result);
    JsonValue::Object(map)
}

pub fn err_response(message: &str) -> JsonValue {
    let mut map = BTreeMap::new();
    map.insert("ok".to_string(), JsonValue::Bool(false));
    map.insert("error".to_string(), JsonValue::Str(message.to_string()));
    JsonValue::Object(map)
}

pub fn dispatch_request(req: &JsonValue) -> JsonValue {
    let Some(obj) = req.as_object() else {
        return err_response("Request must be a JSON object");
    };
    let Some(op) = obj.get("op").and_then(|v| v.as_str()) else {
        return err_response("Missing string field 'op'");
    };
    let empty = BTreeMap::new();
    let payload = obj.get("payload").and_then(|v| v.as_object()).unwrap_or(&empty);

    match op {
        "ping" => {
            let mut res = BTreeMap::new();
            res.insert("worker".to_string(), JsonValue::Str("flake-chaos-worker".to_string()));
            res.insert("version".to_string(), JsonValue::Str(env!("CARGO_PKG_VERSION").to_string()));
            res.insert("forbid_unsafe".to_string(), JsonValue::Bool(true));
            ok_response(JsonValue::Object(res))
        }
        "generate_chaos_schedule" => match handle_generate_chaos_schedule(payload) {
            Ok(val) => ok_response(val),
            Err(e) => err_response(&e),
        },
        "analyze_flake_outcomes" => match handle_analyze_flake_outcomes(payload) {
            Ok(val) => ok_response(val),
            Err(e) => err_response(&e),
        },
        _ => err_response(&format!("Unknown op '{op}'")),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_chaos_schedule_deterministic() {
        let req = json::parse_json(
            r#"{"op":"generate_chaos_schedule","payload":{"test_ids":["t1","t2","t3"],"rounds":3,"seed":7}}"#,
        )
        .unwrap();
        let r1 = dispatch_request(&req);
        let r2 = dispatch_request(&req);
        assert_eq!(r1, r2);
    }

    #[test]
    fn test_analyze_flake_outcomes() {
        let req = json::parse_json(
            r#"{"op":"analyze_flake_outcomes","payload":{"runs":[{"test_id":"t_race","passed":true,"order_index":0,"jitter_ms":1.0},{"test_id":"t_race","passed":false,"order_index":0,"jitter_ms":20.0}]}}"#,
        )
        .unwrap();
        let resp = dispatch_request(&req);
        let res = resp.as_object().unwrap().get("result").unwrap().as_object().unwrap();
        assert_eq!(res.get("flaky_count").and_then(|v| v.as_i64()), Some(1));
    }
}
