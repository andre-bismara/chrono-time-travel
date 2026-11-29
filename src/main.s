; Ecos do Tempo - aventura original para SNES (LoROM)
; A = 8 bits e X/Y = 16 bits em todo o programa. DP = 0, DB = 0.
.p816
.smart

JOY_A     = $0080
JOY_START = $1000
BOX_PAL   = $20          ; BG1 com prioridade

.zeropage
; Direct-page variables: frame, joypad and pointers.
nmi_count: .res 1
ready:     .res 1
joy:       .res 2
joyold:    .res 2
pressed:   .res 2
ptr:       .res 2
ent:       .res 2
sptr:      .res 2
cursor:    .res 2
linest:    .res 2
src:       .res 2

.bss
sndseq:  .res 1
sndsong: .res 1
blipn:   .res 1
; Game state: screen buffer, sprites, story flags, player, enemy and scratch.
bg1map:  .res 2048
oam:     .res 544
flags:   .res 8
cur_map: .res 1
hx:      .res 1
hy:      .res 1
nx:      .res 1
ny:      .res 1
face:    .res 1          ; 0 baixo, 1 cima, 2 esquerda, 3 direita
walk:    .res 1
oamidx:  .res 2
hp:      .res 1
maxhp:   .res 1
mp:      .res 1
maxmp:   .res 1
atk:     .res 1
level:   .res 1
potions: .res 1
enemy:   .res 1
ehp:     .res 1
sel:     .res 1
dmg:     .res 1
seed:    .res 1
tmp:     .res 1
tmp2:    .res 1
count:   .res 1
spr_x:   .res 1
spr_y:   .res 1
spr_t:   .res 1
spr_a:   .res 1

; load8x: load an unsigned byte into X.
.macro load8x addr       ; X = byte sem sinal
  rep #$20
  lda addr
  and #$00FF
  tax
  sep #$20
.endmacro
; at: move the text cursor to a row and column.
.macro at row, col
  ldx #((row*32+col)*2)
  stx cursor
  stx linest
.endmacro
; text: print a string at a position.
.macro text row, col, str
  at row, col
  ldx #str
  jsr print
.endmacro
; number: print a byte variable at a position.
.macro number row, col, var
  at row, col
  lda var
  jsr print_num
.endmacro
; vram: copy a block to video memory by DMA.
.macro vram dest, source, len
  ldx #dest
  stx $2116
  ldx #$1801
  stx $4300
  ldx source
  stx $4302
  stz $4304
  ldx #len
  stx $4305
  lda #1
  sta $420B
.endmacro
; cgram: copy colours to palette memory by DMA.
.macro cgram index, source, len
  lda #index
  sta $2121
  ldx #$2200
  stx $4300
  ldx source
  stx $4302
  stz $4304
  ldx #len
  stx $4305
  lda #1
  sta $420B
.endmacro

.code
; reset: power-on setup of CPU, video, RAM and sound, then the title screen.
reset:
  sei
  clc
  xce
  rep #$38
  ldx #$1FFF
  txs
  lda #$0000
  tcd
  sep #$20
  phk
  plb
  lda #$80
  sta $2100
  stz $4200
  stz $420B
  stz $420C
  ldx #$2101
@regs:                      ; zera os registradores da PPU
  stz $00,x
  stz $00,x
  inx
  cpx #$2134
  bne @regs
  ldx #$0000
@ram:
  stz $00,x
  inx
  cpx #$1F00
  bne @ram
  lda #$80                  ; limpa a VRAM
  sta $2115
  ldx #$0000
  stx $2116
  ldy #$8000
@vr:
  stx $2118
  dey
  bne @vr
  jsr spc_boot
  vram $1000, #font, 200*16
  vram $2000, #bgtiles, 6*64
  vram $4000, #objtiles, 2048
  cgram 0, #uipal, 8
  cgram 128, #objpal, 32
  lda #$02
  sta $2101                 ; sprites 8x8/16x16 em $4000
  stz $2105                 ; modo 0
  lda #$04
  sta $2108                 ; mapa do BG2 em $0400
  lda #$21
  sta $210B                 ; letras em $1000, cenário em $2000
  lda #$FF                  ; rolagem vertical -1
  sta $210E
  sta $210E
  sta $2110
  sta $2110
  lda #$13
  sta $212C

; title: show the title screen, wait for the player and start a new game.
title:
  ldx #$01FF
  stx joyold
  ldx #$1FFF
  txs
  stz sndsong
  lda #MUS_TITLE
  jsr music
  lda #4
  jsr load_screen
  text 6, 9, t_title
  text 9, 5, t_sub
  text 18, 10, t_press
  text 21, 4, t_keys
  text 24, 4, t_by
  text 26, 9, t_author
  stz oamidx
  stz oamidx+1
  lda #SPR_LIA_DOWN
  sta spr_t
  lda #96
  ldy #104
  jsr put_at
  lda #SPR_PORTAL
  sta spr_t
  lda #144
  ldy #104
  jsr put_at
  lda #$81
  sta $4200
@wait:
  jsr wait_frame
  inc seed
  rep #$20
  lda pressed
  and #(JOY_START|JOY_A)
  sep #$20
  beq @wait
  lda #SFX_CONFIRM
  jsr sound
  lda seed
  ora #1
  sta seed
  ldx #0
@clr:
  stz flags,x
  inx
  cpx #8
  bne @clr
  lda #40
  sta hp
  sta maxhp
  lda #12
  sta mp
  sta maxmp
  lda #9
  sta atk
  lda #1
  sta level
  lda #2
  sta potions
  stz cur_map
  lda #112
  sta hx
  lda #128
  sta hy
  stz face
  jsr load_map

; ---------------- exploração ----------------
; main_loop: draw the world, then interact (A) or walk.
main_loop:
  jsr draw_world
  jsr wait_frame
  lda pressed
  and #JOY_A
  beq @move
  jsr interact
  bra main_loop
@move:
  jsr step
  jsr step
  bra main_loop

; step: move one pixel in the held direction unless blocked.
step:
  lda hx
  sta nx
  lda hy
  sta ny
  lda joy+1
  bit #$08
  beq :+
  dec ny
  ldx #1
  bra @go
: bit #$04
  beq :+
  inc ny
  ldx #0
  bra @go
: bit #$02
  beq :+
  dec nx
  ldx #2
  bra @go
: bit #$01
  beq @none
  inc nx
  ldx #3
@go:
  txa
  sta face
  jsr blocked
  bcs @none
  lda nx
  sta hx
  lda ny
  sta hy
  inc walk
@none:
  rts

; carry = 1 se (nx,ny) colide com o cenário ou com um personagem
; blocked: test the hero's corners against scenery and characters.
blocked:
  lda cur_map
  rep #$20
  and #$00FF
  asl
  tax
  lda tbl_col,x
  sta ptr
  sep #$20
; corner: check one corner of the new position.
.macro corner dx_, dy_
  lda ny
  clc
  adc #dy_
  and #$F0
  sta tmp
  lda nx
  clc
  adc #dx_
  lsr
  lsr
  lsr
  lsr
  ora tmp
  rep #$20
  and #$00FF
  tay
  sep #$20
  lda (ptr),y
  beq :+
  jmp @yes
:
.endmacro
  corner 3, 9
  corner 12, 9
  corner 3, 15
  corner 12, 15
  jsr first_entity
@ents:
  bcs @no
  ldy #1
  lda (ent),y
  sec
  sbc nx
  jsr abs8
  cmp #12
  bcs @next
  iny
  lda (ent),y
  sec
  sbc ny
  jsr abs8
  cmp #10
  bcc @yes
@next:
  jsr next_entity
  bra @ents
@yes:
  sec
  rts
@no:
  clc
  rts

abs8:                       ; |resultado de uma subtração| (usa o carry)
  bcs :+
  eor #$FF
  inc a
: rts

; percorre as entidades visíveis: carry = 1 quando acabam
; first_entity: start iterating the current map's visible characters and objects.
first_entity:
  lda cur_map
  rep #$20
  and #$00FF
  asl
  tax
  lda tbl_ent,x
  sta ent
  sep #$20
  bra check_entity
; next_entity: advance to the next entry.
next_entity:
  rep #$20
  lda ent
  clc
  adc #7
  sta ent
  sep #$20
; check_entity: skip entries hidden by story flags.
check_entity:
  lda (ent)
  cmp #$FF
  beq @end
  ldy #3
  load8x {(ent),y}
  cpx #0
  beq :+
  lda flags,x
  beq next_entity
: ldy #4
  load8x {(ent),y}
  cpx #0
  beq :+
  lda flags,x
  bne next_entity
: clc
  rts
@end:
  sec
  rts

; interact: run the script of a character within reach.
interact:
  jsr first_entity
@l:
  bcs @none
  ldy #1
  lda (ent),y
  sec
  sbc hx
  jsr abs8
  cmp #22
  bcs @next
  iny
  lda (ent),y
  sec
  sbc hy
  jsr abs8
  cmp #22
  bcs @next
  ldy #5
  rep #$20
  lda (ent),y
  sta sptr
  sep #$20
  jmp run_script
@next:
  jsr next_entity
  bra @l
@none:
  rts

; draw_world: draw the hero and the visible entities as sprites.
draw_world:
  jsr oam_clear
  lda walk
  and #8
  lsr
  lsr
  lsr
  sta tmp2                  ; balanço ao andar
  stz spr_a
  lda face
  bne :+
  lda #SPR_LIA_DOWN
  bra @t
: cmp #1
  bne :+
  lda #SPR_LIA_UP
  bra @t
: cmp #2
  bne :+
  lda #$40
  sta spr_a
: lda #SPR_LIA_SIDE
@t:
  sta spr_t
  lda hy
  sec
  sbc tmp2
  sta spr_y
  lda hx
  sta spr_x
  jsr put_sprite
  stz spr_a
  jsr first_entity
@l:
  bcs @done
  lda (ent)
  sta spr_t
  ldy #1
  lda (ent),y
  sta spr_x
  iny
  lda (ent),y
  sta spr_y
  jsr put_sprite
  jsr next_entity
  bra @l
@done:
  rts

; put_at: set position, then add a sprite (put_sprite).
put_at:                     ; A = x, Y = y, spr_t = desenho
  sta spr_x
  tya
  sta spr_y
  stz spr_a
; put_sprite: append one sprite to the OAM buffer.
put_sprite:
  ldx oamidx
  lda spr_x
  sta oam,x
  lda spr_y
  sta oam+1,x
  lda spr_t
  sta oam+2,x
  lda spr_a
  ora #$20
  sta oam+3,x
  inx
  inx
  inx
  inx
  stx oamidx
  rts

; oam_clear: hide all sprites.
oam_clear:
  ldx #0
  stx oamidx
@l:
  stz oam,x
  lda #$F0
  sta oam+1,x
  stz oam+2,x
  stz oam+3,x
  inx
  inx
  inx
  inx
  cpx #512
  bne @l
  lda #$AA                  ; todos 16x16
@h:
  sta oam,x
  inx
  cpx #544
  bne @h
  rts

; A = cenário. Carrega com a tela apagada.
; load_screen: load one background and its palette.
load_screen:
  pha
  stz $4200
  stz ready
  lda #$80
  sta $2100
  sta $2115
  pla
  rep #$20
  and #$00FF
  asl
  tax
  lda tbl_map,x
  sta src
  lda tbl_pal,x
  sta ptr
  sep #$20
  vram $0400, src, 2048
  cgram 32, ptr, 8
  ldx #0
@c:
  stz bg1map,x
  inx
  cpx #2048
  bne @c
  jsr oam_clear
  jsr upload
  lda #$0F
  sta $2100
  lda $4210
  lda #$81
  sta $4200
  rts

; load_map: switch music, load the current map and print its name.
load_map:
  lda cur_map
  clc
  adc #MUS_VILLAGE
  jsr music
  lda cur_map
  jsr load_screen
  lda cur_map
  rep #$20
  and #$00FF
  asl
  tax
  lda tbl_name,x
  tax
  sep #$20
  phx
  at 1, 2
  plx
  jmp print

; upload: copy the text/background buffer and sprites to video hardware.
upload:
  lda #$80
  sta $2115
  vram $0000, #bg1map, 2048
  ldx #0
  stx $2102
  ldx #$0400
  stx $4300
  ldx #oam
  stx $4302
  stz $4304
  ldx #544
  stx $4305
  lda #1
  sta $420B
  rts

; nmi: during vblank, upload the frame if it is ready.
nmi:
  rep #$30
  pha
  phx
  phy
  sep #$20
  lda $4210
  lda ready
  beq :+
  jsr upload
: inc nmi_count
  rep #$30
  ply
  plx
  pla
; irq: unused interrupts return immediately.
irq:
  rti
.a8
.i16

; wait_frame: wait for the next frame and read newly pressed buttons.
wait_frame:
  lda #1
  sta ready
  lda nmi_count
@w:
  wai
  cmp nmi_count
  beq @w
  stz ready
@j:
  lda $4212
  and #1
  bne @j
  rep #$20
  lda joy
  sta joyold
  lda $4218
  sta joy
  lda joyold
  eor #$FFFF
  and joy
  sta pressed
  sep #$20
  rts

; wait_a: wait until A or Start is pressed.
wait_a:
  jsr wait_frame
  rep #$20
  lda pressed
  and #(JOY_A|JOY_START)
  sep #$20
  beq wait_a
  rts

; ---------------- som ----------------
; spc_boot: upload the sound driver to the SPC700.
spc_boot:                   ; envia o driver pelo protocolo do boot do SPC700
  rep #$20
: lda $2140
  cmp #$BBAA
  bne :-
  lda #$0200
  sta $2142
  sep #$20
  lda #1
  sta $2141
  lda #$CC
  sta $2140
: cmp $2140
  bne :-
  ldx #0
@send:
  lda spc,x
  sta $2141
  txa
  sta $2140
: cmp $2140
  bne :-
  inx
  cpx #SPC_SIZE
  bne @send
  ldy #$0200
  sty $2142
  stz $2141
  txa
  inc a
  bne :+
  inc a
: sta $2140
  sta sndseq
: cmp $2140
  bne :-
: lda $2140                 ; espera o driver avisar que está pronto
  cmp #$A5
  bne :-
  rts

; sound: send a sound or music command to the driver.
sound:                      ; A = efeito ou música; preserva X e Y
  phx
  sta $2141
  inc sndseq
  lda sndseq
  sta $2140
  ldx #0
@w:
  cmp $2140
  beq @ok
  dex
  bne @w
@ok:
  plx
  rts

; music: play a song unless it is already playing.
music:                      ; A = música; não reinicia a que já está tocando
  cmp sndsong
  beq :+
  sta sndsong
  jmp sound
: rts

; ---------------- texto ----------------
; putc: write one character and advance the cursor.
putc:                       ; A = letra, escreve em cursor e avança
  ldx cursor
  sta bg1map,x
  lda #BOX_PAL
  sta bg1map+1,x
  inx
  inx
  stx cursor
  rts

; newline: move the cursor to the start of the next line.
newline:
  rep #$20
  lda linest
  clc
  adc #128
  sta linest
  sta cursor
  sep #$20
  rts

; print: draw a zero-terminated string ($FE = new line).
print:                      ; X = texto terminado em zero
  stx src
@l:
  lda (src)
  beq @end
  cmp #$FE
  bne :+
  jsr newline
  bra @n
: jsr putc
@n:
  ldx src
  inx
  stx src
  bra @l
@end:
  rts

; print_num: draw a byte as a number, 3 columns wide.
print_num:                  ; A = 0..255, ocupa 3 colunas
  stz count
  ldy #0
@h:
  cmp #100
  bcc @th
  sbc #100
  iny
  bra @h
@th:
  sta tmp
  cpy #0
  beq :+
  tya
  clc
  adc #CH_0
  jsr putc
  inc count
: ldy #0
  lda tmp
@t:
  cmp #10
  bcc @u
  sbc #10
  iny
  bra @t
@u:
  sta tmp
  cpy #0
  bne :+
  lda count
  beq @one
: tya
  clc
  adc #CH_0
  jsr putc
  inc count
@one:
  lda tmp
  clc
  adc #CH_0
  jsr putc
  inc count
@pad:
  lda count
  cmp #3
  bcs @end
  lda #CH_SPACE
  jsr putc
  inc count
  bra @pad
@end:
  rts

; caixa nas linhas Y=topo .. A=base, colunas 1..30
; draw_box: draw a dialogue/menu box between two rows.
draw_box:
  sta tmp2
  tya
  sta tmp
@row:
  lda tmp
  rep #$20
  and #$00FF
  xba
  lsr
  lsr                       ; linha * 64
  inc a
  inc a                     ; coluna 1
  sta cursor
  sep #$20
  tya
  cmp tmp
  bne :+
  lda #CH_TL
  jsr putc
  lda #CH_T
  jsr fill28
  lda #CH_TR
  bra @last
: lda tmp
  cmp tmp2
  bne :+
  lda #CH_BL
  jsr putc
  lda #CH_B
  jsr fill28
  lda #CH_BR
  bra @last
: lda #CH_L
  jsr putc
  lda #CH_SPACE
  jsr fill28
  lda #CH_R
@last:
  jsr putc
  lda tmp
  cmp tmp2
  beq @end
  inc tmp
  bra @row
@end:
  rts
; fill28: write the same character 28 times.
fill28:
  pha
  lda #28
  sta count
  pla
@l:
  pha
  jsr putc
  pla
  dec count
  bne @l
  rts

; clear_rows: erase the bottom text area.
clear_rows:                 ; apaga as linhas 17..27
  ldx #(17*64)
@l:
  stz bg1map,x
  inx
  cpx #(28*64)
  bne @l
  rts

; say: show dialogue page by page with a typing effect (hold A to speed up).
say:                        ; X = fala (páginas separadas por $FD)
  stx src
@page:
  ldy #19
  lda #26
  jsr draw_box
  at 20, 2
@char:
  lda (src)
  beq @pause
  ldx src
  inx
  stx src
  cmp #$FD
  beq @pause_more
  cmp #$FE
  bne :+
  jsr newline
  bra @char
: jsr putc
  inc blipn
  lda blipn
  and #3
  bne :+
  lda #SFX_BLIP
  jsr sound
: lda joy
  and #JOY_A
  bne @char                 ; segurar A acelera
  jsr wait_frame
  bra @char
@pause_more:
  jsr arrow
  bra @page
@pause:
  jsr arrow
  jmp clear_rows
; arrow: show the continue arrow and wait for the button.
arrow:
  at 25, 29
  lda #CH_ARROW
  jsr putc
  jsr wait_a
  lda #SFX_CONFIRM
  jmp sound

; ---------------- roteiro ----------------
; fetch: read the next script byte.
fetch:
  lda (sptr)
  ldx sptr
  inx
  stx sptr
  rts
; fetchw: read the next script word.
fetchw:
  rep #$20
  lda (sptr)
  tax
  inc sptr
  inc sptr
  sep #$20
  rts

; run_script: story interpreter; dispatch the next opcode.
run_script:
  jsr fetch
  rep #$20
  and #$00FF
  asl
  tax
  sep #$20
  jmp (op_table,x)
; Opcode handler table.
op_table:
  .word op_end, op_say, op_set, op_ifset, op_battle, op_map, op_heal, op_potion, op_ending, op_jump
; op_end: finish the script.
op_end:
  rts
; op_say: show dialogue.
op_say:
  jsr fetchw
  jsr say
  bra run_script
; op_set: set a story flag.
op_set:
  jsr fetch
  rep #$20
  and #$00FF
  tax
  sep #$20
  lda #1
  sta flags,x
  bra run_script
; op_ifset: jump if a flag is set.
op_ifset:
  jsr fetch
  rep #$20
  and #$00FF
  tay
  sep #$20
  jsr fetchw
  lda flags,y
  beq run_script
  stx sptr
  bra run_script
; op_jump: unconditional jump.
op_jump:
  jsr fetchw
  stx sptr
  jmp run_script
; op_battle: fight an enemy.
op_battle:
  jsr fetch
  sta enemy
  jsr battle
  bcs op_end
  jmp run_script
; op_map: travel to another map.
op_map:
  lda #SFX_PORTAL
  jsr sound
  jsr fetch
  sta cur_map
  jsr fetch
  asl
  asl
  asl
  asl
  sta hx
  jsr fetch
  asl
  asl
  asl
  asl
  sta hy
  jsr load_map
  jmp run_script
; op_heal: restore the player.
op_heal:
  jsr restore
  lda #SFX_POTION
  jsr sound
  jmp run_script
; op_potion: refill potions.
op_potion:
  lda #3
  sta potions
  jmp run_script
; op_ending: show the final screen, then return to the title.
op_ending:
  lda #MUS_ENDING
  jsr music
  lda #4
  jsr load_screen
  text 6, 4, t_end1
  text 10, 4, t_end2
  text 18, 14, t_fim
  text 20, 7, t_thanks
  text 22, 4, t_by
  text 24, 9, t_author
  text 26, 10, t_again
  stz oamidx
  stz oamidx+1
  lda #SPR_LIA_DOWN
  sta spr_t
  lda #120
  ldy #126
  jsr put_at
  jsr wait_a
  jmp title

; restore: refill HP and MP.
restore:
  lda maxhp
  sta hp
  lda maxmp
  sta mp
  rts

; random: small pseudo-random number from a shift register.
random:                     ; A = 0..3
  lda seed
  asl
  bcc :+
  eor #$1D
: sta seed
  and #3
  rts

; ---------------- batalha ----------------
; retorna carry = 0 na vitória, 1 na derrota
; battle: turn-based fight against the current enemy.
battle:
  lda #MUS_BATTLE
  jsr music
  lda #4
  jsr load_screen
  load8x enemy
  lda en_hp,x
  sta ehp
  stz sel
  jsr battle_sprites
  load8x enemy
  rep #$20
  txa
  asl
  tax
  lda en_name,x
  tax
  sep #$20
  phx
  at 2, 6
  plx
  jsr print
  text 4, 6, t_enemy
  ldy #17
  lda #26
  jsr draw_box
; menu: choose attack, time pulse or potion.
menu:
  jsr status
  jsr clear_message
  text 21, 4, t_c0
  text 23, 4, t_c1
  text 25, 4, t_c2
  number 25, 24, potions
@input:
  at 21, 2
  lda #0
  jsr mark
  at 23, 2
  lda #1
  jsr mark
  at 25, 2
  lda #2
  jsr mark
  jsr wait_frame
  lda pressed+1
  bit #$08
  beq :+
  lda sel
  beq @input
  dec sel
  lda #SFX_CURSOR
  jsr sound
  jmp @input
: bit #$04
  beq :+
  lda sel
  cmp #2
  beq @input
  inc sel
  lda #SFX_CURSOR
  jsr sound
  jmp @input
: lda pressed
  and #JOY_A
  bne :+
  jmp @input
: lda #SFX_CONFIRM
  jsr sound
  lda sel
  bne :+
  jmp @attack
: cmp #1
  bne :+
  jmp @pulse
:
  lda potions
  bne :+
  ldx #t_nopot
  jsr message
  jmp menu
: dec potions
  lda hp
  clc
  adc #30
  bcs @full
  cmp maxhp
  bcc @heal
@full:
  lda maxhp
@heal:
  sta hp
  jsr status
  lda #SFX_POTION
  jsr sound
  ldx #t_drink
  jsr message
  jmp enemy_turn
@attack:
  jsr random
  clc
  adc atk
  sta dmg
  lda #SFX_ATTACK
  jsr sound
  ldx #t_dmg
  bra @hit
@pulse:
  lda mp
  cmp #4
  bcs :+
  ldx #t_nopm
  jsr message
  jmp menu
: sec
  sbc #4
  sta mp
  jsr random
  sta dmg
  lda atk
  asl
  clc
  adc #2
  adc dmg
  sta dmg
  lda #SFX_PULSE
  jsr sound
  ldx #t_pulse
@hit:
  phx
  jsr blink
  lda ehp
  sec
  sbc dmg
  bcs :+
  lda #0
: sta ehp
  jsr status
  plx
  jsr message_dmg
  lda ehp
  beq :+
  jmp enemy_turn
:
  inc level
  lda maxhp
  clc
  adc #12
  sta maxhp
  lda maxmp
  clc
  adc #4
  sta maxmp
  lda atk
  clc
  adc #3
  sta atk
  jsr restore
  jsr status
  lda #MUS_SILENCE
  jsr music
  lda #SFX_WIN
  jsr sound
  ldx #t_win
  jsr message
  jsr load_map
  clc
  rts
; enemy_turn: the enemy attacks; handle defeat or return to the menu.
enemy_turn:
  load8x enemy
  jsr random
  clc
  adc en_atk,x
  sta dmg
  lda hp
  sec
  sbc dmg
  bcs :+
  lda #0
: sta hp
  jsr status
  lda #SFX_HURT
  jsr sound
  ldx #t_edmg
  jsr message_dmg
  lda hp
  beq :+
  jmp menu
: lda #MUS_SILENCE
  jsr music
  lda #SFX_LOSE
  jsr sound
  ldx #t_lose
  jsr message
  jsr restore
  jsr load_map
  sec
  rts

; mark: draw the selection arrow if this option is chosen.
mark:                       ; desenha ">" se A = opção escolhida
  cmp sel
  bne :+
  lda #CH_ARROW
  jmp putc
: lda #CH_SPACE
  jmp putc

; status: print level, HP, MP and enemy HP.
status:
  text 15, 2, t_lv
  number 15, 8, level
  text 19, 3, t_pv
  number 19, 6, hp
  text 19, 9, t_bar
  number 19, 10, maxhp
  text 19, 17, t_pm
  number 19, 20, mp
  text 19, 23, t_bar
  number 19, 24, maxmp
  number 4, 22, ehp
  rts

; clear_message: erase the message area.
clear_message:
  ldy #21
@row:
  rep #$20
  tya
  xba
  lsr
  lsr
  clc
  adc #4                    ; coluna 2
  sta cursor
  sep #$20
  lda #CH_SPACE
  jsr fill28
  iny
  cpy #26
  bne @row
  rts

; message: show a line of text and wait for A.
message:                    ; X = texto; espera A
  phx
  jsr clear_message
  at 22, 3
  plx
  jsr print
  jmp wait_a
; message_dmg: show text followed by the damage value.
message_dmg:                ; X = texto seguido do valor do dano
  phx
  jsr clear_message
  at 22, 3
  plx
  jsr print
  lda #CH_SPACE
  jsr putc
  lda dmg
  jsr print_num
  jmp wait_a

; battle_sprites: draw the hero and the enemy.
battle_sprites:
  jsr oam_clear
  lda #SPR_LIA_UP
  sta spr_t
  lda #120
  ldy #104
  jsr put_at
  load8x enemy
  lda en_spr,x
  sta spr_t
  lda #120
  ldy #56
  jsr put_at
  lda enemy
  cmp #2
  bne :+
  lda #SPR_BOSS2
  sta spr_t
  lda #120
  ldy #72
  jsr put_at
: rts

; blink: flash the enemy when hit.
blink:
  lda #24
  sta tmp2
@l:
  jsr battle_sprites
  lda tmp2
  and #4
  beq :+
  lda #$F0                  ; esconde o inimigo (2º e 3º sprites)
  sta oam+5
  sta oam+9
: jsr wait_frame
  dec tmp2
  bne @l
  jmp battle_sprites

.segment "RODATA"
uipal: .word $0000, $7FFF, $2842, $1F7B
.include "data.inc"

.segment "HEADER"
  .byte "ECOS DO TEMPO        "   ; 21 caracteres
  .byte $20, $00, $08, $00, $01, $00, $00
  .word $FFFF, $0000
  ; vetores nativos
  .word 0, 0, irq, irq, irq, nmi, 0, irq
  ; vetores de emulação
  .word 0, 0, irq, 0, irq, irq, reset, irq
