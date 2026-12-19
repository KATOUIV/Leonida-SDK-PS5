"""Conservative checks for direct L.Module.operation calls in syntax-checked Lua 5.4."""
import bisect
import math
import re

from sdk import mask

WORD = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
NUMBER = re.compile(r"0[xX][\da-fA-F]+(?:\.[\da-fA-F]*)?(?:[pP][+-]?\d+)?|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")
TOKEN = re.compile(r"\.\.\.|"+WORD.pattern+"|"+NUMBER.pattern+r"|\S")
OPEN = {"(":")", "[":"]", "{":"}", "if":"end", "do":"end", "function":"end", "repeat":"until"}
CALLBACK_PHASE = {"Events.onStart": (0,"start"), "Events.onTick": (0,"tick"),
                  "Events.onDraw": (0,"draw"), "Events.onStop": (0,"stop"),
                  "Timer.after": (1,"tick"), "Timer.every": (1,"tick")}


class Source:
    def __init__(self, source):
        literals = {}
        code = mask(source, literals)
        self.tokens, self.positions = [], []
        self.newlines = [-1] + [m.start() for m in re.finditer("\n",source)]
        self.ends, self.starts = {}, {}
        stack = []
        for i, hit in enumerate(TOKEN.finditer(code)):
            word = literals.get(hit.start(), hit.group())
            self.tokens.append(word)
            self.positions.append(hit.start())
            if word in OPEN:
                stack.append(i)
            elif stack and word == OPEN[self.tokens[stack[-1]]]:
                start = stack.pop()
                self.ends[start] = i
                self.starts[i] = start

    def location(self, index):
        pos = self.positions[index]
        line = bisect.bisect_right(self.newlines, pos)
        return line, pos-self.newlines[line-1]

    def parts(self, start, separators):
        # Skip nested calls, tables, indices and anonymous functions as units.
        end = self.ends[start]
        i = first = start+1
        while i < end:
            if self.tokens[i] in separators:
                yield first, i
                first = i+1
            i = self.ends.get(i,i)+1
        if first < end:
            yield first,end

    def ungroup(self, lo, hi):
        while lo < hi and self.tokens[lo]=="(" and self.ends.get(lo)==hi-1:
            lo,hi = lo+1,hi-1
        return lo,hi

    def expands(self, lo, hi):
        # Only the last, unparenthesized expression may supply multiple results.
        last = self.tokens[hi-1]
        if last == "...":
            return hi == lo+1
        if last in (")","}"):
            tail = self.starts.get(hi-1,lo)
        elif last.startswith(("'",'"',"[")):
            tail = hi-1
        else:
            return False
        if tail <= lo:
            return False
        i = lo
        while i < tail:
            if self.tokens[i] in ("+","-","*","/","%","^","#","&","|","~","<",">","=","not","and","or"):
                return False
            if self.tokens[i:i+2]==[".","."]:
                return False
            i = self.ends.get(i,i)+1
        return True

    def literal(self, lo, hi):
        lo,hi = self.ungroup(lo,hi)
        if lo >= hi:
            return None,None
        first = self.tokens[lo]
        if self.ends.get(lo)==hi-1 and first in ("{","function"):
            return first,lo
        if hi-lo == 1:
            if first == "nil":
                return "nil",None
            if first in ("false","true"):
                return "boolean",None
            if first.startswith(("'",'"')):
                return "string", first[1:-1] if "\\" not in first else None
            if first.startswith("["):
                mark = first.index("[",1)+1
                value = first[mark:-mark]
                return "string",value.removeprefix("\n")
        if hi-lo == 1 or (hi-lo==2 and first=="-"):
            token = self.tokens[hi-1]
            if NUMBER.fullmatch(token):
                try:
                    if re.fullmatch(r"0[xX][\da-fA-F]+",token):
                        # Lua 5.4 reads hexadecimal integers as a signed 64-bit bit pattern.
                        bits = int(token[2:][-16:],16)
                        value = float(bits - (1<<64) if bits >= (1<<63) else bits)
                    else:
                        value = float.fromhex(token) if token.lower().startswith("0x") else float(token)
                except (ValueError, OverflowError):
                    return "number",None
                return "number", -value if first=="-" else value
        return None,None

    def mismatch(self, lo, hi, expected, types):
        kind,value = self.literal(lo,hi)
        if kind is None or (kind=="nil" and expected.endswith("?")):
            return None
        name = expected.removesuffix("?")
        spec = types.get(name,{})
        category = spec.get("kind")
        if kind == "nil":
            return f"expected {expected}, got nil"
        if category=="json":
            if kind!="function":
                return None
        elif kind=="number" and name in ("number","integer"):
            if value is not None:
                if not math.isfinite(value):
                    return f"expected a finite {name}"
                if name=="integer" and (not value.is_integer() or abs(value)>9007199254740991):
                    return "expected an exact integer"
            return None
        elif kind=="string" and category=="enum":
            if value is not None and value not in spec["values"]:
                return f"unknown {name} value {value!r}, expected " + ", ".join(spec["values"])
            return None
        elif kind=="{" and category=="record":
            return self.record(value,name,spec["fields"],types)
        elif kind=="{" and name.endswith("[]"):
            return None
        elif (kind=="function" and category=="callback") or name==kind:
            return None
        return f"expected {expected}, got " + ("table" if kind=="{" else kind)

    def record(self, start, name, fields, types):
        values = {}
        for a,b in self.parts(start,{",",";"}):
            if a+2<b and WORD.fullmatch(self.tokens[a]) and self.tokens[a+1]=="=":
                key, pos = self.tokens[a], a+2
            elif (a+4<b and self.tokens[a]=="[" and self.tokens[a+2:a+4]==["]","="]):
                kind,key = self.literal(a+1,a+2)
                if kind!="string" or key is None:
                    return None
                pos = a+4
            else:
                return None  # Positional fields or computed keys need runtime validation.
            if key in values:
                return None
            values[key] = (pos,b)
        for key,(a,b) in values.items():
            if key not in fields:
                if self.literal(a,b)[0]!="nil":
                    return f"unknown {name} field {key!r}"
            else:
                reason = self.mismatch(a,b,fields[key],types)
                if reason:
                    return f"{name}.{key} {reason}"
        for key,t in fields.items():
            if not t.endswith("?") and key not in values:
                return f"missing {name}.{key}"
        return None


def check(source, reference, file="main.lua"):
    """Read direct calls only. A function without a known callback site has no inferred phase."""
    src = Source(source)
    t = src.tokens
    results, callbacks, functions = [], {}, []
    for i, token in enumerate(t):
        if token=="function" and i in src.ends:
            functions.append((src.ends[i],callbacks.get(i)))
        elif functions and functions[-1][0]==i:
            functions.pop()
        if (token!="L" or i+5 not in src.ends or t[i+1]!="." or t[i+3]!="."
                or t[i+5]!="(" or (i and t[i-1] in (".",":","function"))):
            continue
        name = t[i+2]+"."+t[i+4]
        operation = reference["operations"].get(name)
        if not operation:
            continue  # Covered by the existing package inspector.
        args = list(src.parts(i+5,{","}))
        if name in CALLBACK_PHASE:
            slot, handler = CALLBACK_PHASE[name]
            if slot<len(args):
                begin,end = src.ungroup(*args[slot])
                if begin<end and t[begin]=="function" and src.ends.get(begin)==end-1:
                    callbacks[begin] = handler

        def issue(kind, message, at=i):
            line,column = src.location(at)
            results.append(dict(file=file,line=line,column=column,kind=kind,
                                operation=name,message=name+" "+message))

        phase = functions[-1][1] if functions else "start"
        if phase and phase not in operation["phases"]:
            issue("PhaseError",f"cannot run during {phase}, allowed in " + ", ".join(operation["phases"]))
        params = list(operation["params"].items())
        missing = [key for key,expected in params[len(args):] if not expected.endswith("?")]
        if missing and not (args and src.expands(*args[-1])):
            issue("ArityError","missing required argument(s) " + ", ".join(missing))
        for (lo,hi),(key,expected) in zip(args,params):
            reason = src.mismatch(lo,hi,expected,reference["types"])
            if reason:
                issue("ArgumentError",f"argument {key} {reason}",lo)
            elif key in operation.get("ranges",{}):
                kind,value = src.literal(lo,hi)
                low,high = operation["ranges"][key]
                if kind=="number" and value is not None and (value<low or (high is not None and value>high)):
                    bounds = f"at least {low}" if high is None else f"in {low}..{high}"
                    issue("ArgumentError",f"argument {key} must be {bounds}",lo)
        # Runtime accepts extra nil returns. Do not guess whether a dynamic value will be nil.
        for lo,hi in args[len(params):]:
            if src.literal(lo,hi)[0] not in (None,"nil"):
                issue("ArityError",f"takes at most {len(params)} arguments",lo)
                break
    return results
