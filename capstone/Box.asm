// Box.asm
// K = 32: starts at row 32, 20 rows tall, 16*((32 mod 4)+1) = 16 pixels wide.
// Row 32 starts at 16384 + 32*32 = 17408.

    @17408
    D=A
    @boxBase
    M=D

(LOOP)
    @KBD
    D=M
    @DRAW
    D;JNE
    @CLEAR
    0;JMP

(DRAW)
    @boxBase
    D=M
    @rowAddr
    M=D
    @20
    D=A
    @rowsLeft
    M=D

(DRAW_ROW)
    @rowAddr
    D=M
    @wordAddr
    M=D
    @1
    D=A
    @wordsLeft
    M=D

(DRAW_WORD)
    @wordAddr
    A=M
    M=-1
    @wordAddr
    M=M+1
    @wordsLeft
    M=M-1
    D=M
    @DRAW_WORD
    D;JNE

    @rowAddr
    D=M
    @32
    D=D+A
    @rowAddr
    M=D
    @rowsLeft
    M=M-1
    D=M
    @DRAW_ROW
    D;JNE

    @LOOP
    0;JMP

(CLEAR)
    @boxBase
    D=M
    @rowAddr
    M=D
    @20
    D=A
    @rowsLeft
    M=D

(CLEAR_ROW)
    @rowAddr
    D=M
    @wordAddr
    M=D
    @1
    D=A
    @wordsLeft
    M=D

(CLEAR_WORD)
    @wordAddr
    A=M
    M=0
    @wordAddr
    M=M+1
    @wordsLeft
    M=M-1
    D=M
    @CLEAR_WORD
    D;JNE

    @rowAddr
    D=M
    @32
    D=D+A
    @rowAddr
    M=D
    @rowsLeft
    M=M-1
    D=M
    @CLEAR_ROW
    D;JNE

    @LOOP
    0;JMP
