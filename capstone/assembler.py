cd "C:\Users\Riya Singh\OneDrive\Desktop\capstone"
CPUEmulatorimport argparse
import re
import sys
from pathlib import Path

PREDEFINED = {
    "SP": 0,
    "LCL": 1,
    "ARG": 2,
    "THIS": 3,
    "THAT": 4,
    **{f"R{i}": i for i in range(16)},
    "SCREEN": 16384,
    "KBD": 24576,
}

COMP = {
    "0": "0101010",
    "1": "0111111",
    "-1": "0111010",
    "D": "0001100",
    "A": "0110000",
    "M": "1110000",
    "!D": "0001101",
    "!A": "0110001",
    "!M": "1110001",
    "-D": "0001111",
    "-A": "0110011",
    "-M": "1110011",
    "D+1": "0011111",
    "A+1": "0110111",
    "M+1": "1110111",
    "D-1": "0001110",
    "A-1": "0110010",
    "M-1": "1110010",
    "D+A": "0000010",
    "D+M": "1000010",
    "D-A": "0010011",
    "D-M": "1010011",
    "A-D": "0000111",
    "M-D": "1000111",
    "D&A": "0000000",
    "D&M": "1000000",
    "D|A": "0010101",
    "D|M": "1010101",
}

JUMP = {
    "": "000",
    "JGT": "001",
    "JEQ": "010",
    "JGE": "011",
    "JLT": "100",
    "JNE": "101",
    "JLE": "110",
    "JMP": "111",
}

LABEL_RE = re.compile(r"^\(([^()\s]+)\)$")
SYMBOL_RE = re.compile(r"^[A-Za-z_.$:][A-Za-z0-9_.$:]*$")


class Assembler:
    def __init__(self, source: Path) -> None:
        self.source = source
        self.lines: list[tuple[int, str]] = []
        self.labels: dict[str, int] = {}
        self.label_lines: dict[str, int] = {}
        self.variables: dict[str, int] = {}
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.instructions: list[str] = []
        self.next_variable = 16

    def error(self, lineno: int, message: str) -> None:
        self.errors.append(f"Line {lineno}: {message}")

    def read(self) -> None:
        text = self.source.read_text(encoding="utf-8", errors="replace")
        for lineno, raw in enumerate(text.splitlines(), start=1):
            code = raw.split("//", 1)[0].strip()
            if code:
                self.lines.append((lineno, code))

    def first_pass(self) -> None:
        rom_address = 0
        for lineno, line in self.lines:
            if line.startswith("("):
                match = LABEL_RE.match(line)
                if not match:
                    self.error(lineno, f"invalid label: {line}")
                    continue
                name = match.group(1)
                if not SYMBOL_RE.match(name):
                    self.error(lineno, f"invalid label name: {name}")
                    continue
                if name in self.labels:
                    self.warnings.append(
                        f"Warning: Line {lineno}: label '{name}' is already defined "
                        f"at line {self.label_lines[name]}"
                    )
                    continue
                self.labels[name] = rom_address
                self.label_lines[name] = lineno
            else:
                rom_address += 1

    def resolve_symbol(self, lineno: int, name: str) -> int | None:
        if not SYMBOL_RE.match(name):
            self.error(lineno, f"invalid symbol: {name}")
            return None
        if name in PREDEFINED:
            return PREDEFINED[name]
        if name in self.labels:
            return self.labels[name]
        if name not in self.variables:
            if self.next_variable > 16383:
                self.error(lineno, "out of RAM space for variables")
                return None
            self.variables[name] = self.next_variable
            self.next_variable += 1
        return self.variables[name]

    def translate_a(self, lineno: int, line: str) -> str | None:
        operand = line[1:].strip()
        if not operand:
            self.error(lineno, "invalid instruction: @ has no operand")
            return None
        if operand.isdigit():
            value = int(operand)
            if value > 32767:
                self.error(lineno, f"address out of range: {operand}")
                return None
        else:
            value = self.resolve_symbol(lineno, operand)
            if value is None:
                return None
        return "0" + format(value, "015b")

    def translate_c(self, lineno: int, line: str) -> str | None:
        if line.count("=") > 1 or line.count(";") > 1:
            self.error(lineno, f"invalid instruction: {line}")
            return None

        dest = ""
        rest = line
        if "=" in line:
            dest, rest = line.split("=", 1)
            if not dest.strip():
                self.error(lineno, f"invalid instruction: {line}")
                return None

        comp = rest
        jump = ""
        if ";" in rest:
            comp, jump = rest.split(";", 1)

        dest = dest.strip()
        comp = comp.strip()
        jump = jump.strip()

        if not comp:
            self.error(lineno, f"invalid instruction: {line}")
            return None
        if comp not in COMP:
            self.error(lineno, f"invalid instruction: {line} (unknown computation '{comp}')")
            return None
        if dest and (any(bit not in "ADM" for bit in dest) or len(set(dest)) != len(dest)):
            self.error(lineno, f"invalid instruction: {line} (unknown destination '{dest}')")
            return None
        if jump not in JUMP:
            self.error(lineno, f"invalid instruction: {line} (unknown jump '{jump}')")
            return None

        dest_bits = (
            ("1" if "A" in dest else "0")
            + ("1" if "D" in dest else "0")
            + ("1" if "M" in dest else "0")
        )
        return "111" + COMP[comp] + dest_bits + JUMP[jump]

    def second_pass(self) -> None:
        for lineno, line in self.lines:
            if line.startswith("("):
                if LABEL_RE.match(line):
                    continue
                self.error(lineno, f"invalid instruction: {line}")
                continue
            if line.startswith("@"):
                binary = self.translate_a(lineno, line)
            else:
                binary = self.translate_c(lineno, line)
            if binary is not None:
                self.instructions.append(binary)

    def symbols_text(self) -> str:
        out = [
            "# Symbol table",
            f"# Source: {self.source.name}",
            f"# Instructions: {len(self.instructions)}",
            "",
            "[LABELS - ROM addresses]",
        ]
        if self.label_lines:
            for name in sorted(self.label_lines, key=lambda n: (self.labels[n], n)):
                out.append(f"{name}\t{self.labels[name]}\t(line {self.label_lines[name]})")
        else:
            out.append("# (none)")
        out.extend(["", "[VARIABLES - RAM addresses]"])
        if self.variables:
            for name in sorted(self.variables, key=lambda n: (self.variables[n], n)):
                out.append(f"{name}\t{self.variables[name]}")
        else:
            out.append("# (none)")
        out.extend(["", "[PREDEFINED]"])
        for name, value in PREDEFINED.items():
            out.append(f"{name}\t{value}")
        return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Translate a Hack .asm program into .hack")
    parser.add_argument("source", type=Path, help="input .asm file")
    parser.add_argument("-o", "--output", type=Path, help="output .hack file")
    parser.add_argument("--symbols", type=Path, help="output symbol table (default: symbols.txt)")
    args = parser.parse_args(argv)

    if not args.source.is_file():
        print(f"error: file not found: {args.source}", file=sys.stderr)
        return 1

    output = args.output or args.source.with_suffix(".hack")
    symbols_path = args.symbols or output.parent / "symbols.txt"

    assembler = Assembler(args.source)
    assembler.read()
    assembler.first_pass()
    assembler.second_pass()

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(assembler.instructions) + ("\n" if assembler.instructions else ""), encoding="utf-8")
    symbols_path.parent.mkdir(parents=True, exist_ok=True)
    symbols_path.write_text(assembler.symbols_text(), encoding="utf-8")

    for warning in assembler.warnings:
        print(warning, file=sys.stderr)
    for error in assembler.errors:
        print(error, file=sys.stderr)

    print(f"Wrote {len(assembler.instructions)} instructions to {output}")
    print(f"Wrote {len(assembler.labels)} labels and {len(assembler.variables)} variables to {symbols_path}")
    if assembler.errors:
        print(f"{len(assembler.errors)} error(s); assembly failed.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
