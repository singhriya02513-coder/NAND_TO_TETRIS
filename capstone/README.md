# Capstone

K = 32 (last two digits of the roll number).

Files:

- CPU.hdl, Memory.hdl, Computer.hdl
- assembler.py
- Box.asm, Box.hack, symbols.txt
- official .tst and .cmp files for project 5
- screenshots/ (test results and box)

Assemble a program:

    python assembler.py Box.asm

The output is Box.hack. The symbol table is written to symbols.txt. Use -o and
--symbols to choose other names:

    python assembler.py asm/Pong.asm -o asm/Pong.hack

Tests:

Put the nand2tetris tools folder on PATH and run the test scripts, for example:

    HardwareSimulator CPU.tst
    HardwareSimulator ComputerAdd.tst

Memory.tst asks for keyboard input. Click the Keyboard icon and hold K, then Y,
when the messages appear.

Box:

K = 32, so the box starts at row 32, is 20 rows tall and 16 pixels wide.
Row 32 starts at address 16384 + 32*32 = 17408. Open Box.hack in CPUEmulator and
hold a key to show the box; release the key to clear it.
