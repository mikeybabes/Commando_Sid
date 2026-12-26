; Commando World sound CPU. All numbers hexadecimal where prefixed by 0x.
; Keep the jingle / gate battle priority checks above the layer 1 branch.
 org 0x02d1
 jp select_song
 nop

 org 0x2aab
 call 0x01f7
 ld a,3
 jp init

 org 0x28cc
init:
 ; Start after a complete IRQ so that the first FM load never
 ; shares the command interrupt with the RAM clear.
 ld (0x4004),a
 ; IX is 4100. Clear three voice records and seed their order pointers.
 xor a
 ld l,0 ; CLEAR_LAYER leaves HL at 41c0
 ld (hl),a
 ld de,0x4101
 ld bc,95
 ldir
 ld (0x4005),bc ; LDIR finished with BC=0, reset row and modulation phase
 ld hl,363
 ld (0x4002),hl
 ld hl,0x2ab5
 ld b,3
seed:
 ld a,3
 sub b
 ld (ix+9),a
 ld a,(hl)
 inc hl
 ld (ix+14),a
 ld (ix+4),a
 ld a,(hl)
 inc hl
 ld (ix+15),a
 jp finish_seed

 org 0x0dcd
finish_seed:
 ld (ix+5),a
 ld a,(ix+9)
 ld (ix+6),a
 ld (ix+17),255
 ld de,32
 add ix,de
 djnz more
 ld a,0xaa
 ld (0x4100),a
 ret
more:
 jp seed
select_song:
 ld ix,0x4100
 ld a,(0x4100)
 cp 0xaa
 jp nz,0x02d5
 jp clock

 org 0x3ead
clock:
 ; 62500/262 interrupts per second. 131/625 of these are PAL frames.
 ld hl,(0x4002)
 ld de,131
 add hl,de
 ld de,625
 or a
 sbc hl,de
 jr nc,frame
 add hl,de
 ld (0x4002),hl
 ld a,(0x4004)
 cp 3
 ret nc
 jr dispatch
frame:
 ld (0x4002),hl
 ld hl,0x4006
 inc (hl)
 dec hl
 inc (hl)
 ld a,(hl)
 cp 4
 jr nz,first
 ld (hl),1
first:
 xor a
dispatch:
 ; Stagger the three voices by one IRQ each to spread FM patch loads.
 inc a
 ld (0x4004),a
 dec a
 jr z,voice
 ld de,32
 add ix,de
 dec a
 jr z,voice
 add ix,de
voice:
 ld a,(0x4005)
 cp 1
 jr nz,continue_voice
 ld a,(ix+3)
 or a
 jr z,event
 dec (ix+3)
 jr nz,continue_voice
 bit 5,(ix+19)
 jp z,release_note
continue_voice:
 jp modulate
event:
 ld a,(ix+12)
 or a
 jr z,pattern
 ld h,a
 ld l,(ix+13)
 ld a,(hl)
 cp 255
 jr nz,read_event
pattern:
 ld a,(ix+8)
 or a
 jr z,order
 dec (ix+8)
 ld e,(ix+10)
 ld d,(ix+11)
 jr rewind
order:
 ld h,(ix+5)
 ld l,(ix+4)
 ld a,(hl)
 or a
 jr nz,token
 ld h,(ix+15)
 ld l,(ix+14)
 ld a,(hl)
token:
 inc hl
 ld (ix+5),h
 ld (ix+4),l
 ld b,a
 rlca
 rlca
 rlca
 and 7
 ld (ix+8),a
 ld a,b
 and 31
 ld hl,0x2ab9
 rst 0x28
 ld (ix+10),e
 ld (ix+11),d
rewind:
 ld (ix+12),d
 ld (ix+13),e
read_event:
 call decode
 ld (ix+19),a
 and 31
 ld (ix+3),a
 call both_off
 bit 6,(ix+19)
 jr z,sounding
 ld (ix+18),0
 ret
sounding:
 call reset_effects
 bit 7,(ix+19)
 jr z,note
 call 0x051e
 bit 7,a
 jp nz,set_slide
 ld (ix+16),a
note:
 call 0x051e
 cp 97
 jr c,in_range
 ; The first voice reads a different state byte on the $68 bell.
 ld a,(ix+9)
 or a
 ld a,51
 jr z,in_range
 ld a,71
in_range:
 ld (ix+18),a
 ld a,(ix+16)
 ld hl,voices
 rst 0x18
 ld a,(hl)
 call select_pair
 call timbre
key:
 ld a,(ix+18)
 ld hl,0x0135
 rst 0x28
 jp both_on
modulate:
 ; PAL tick. Update pitch without re-triggering the attack. Capcom's
 ; register pair writer needs B=channel and the high/low bytes at +1/+2.
 call timbre
 ld a,(ix+18)
 or a
 ret z
 ld c,a
 ld a,(ix+16)
 cp 2
 ret z
 cp 6
 jp z,lead
 or a
 jp z,vibrato
 cp 12
 jp z,falling
 cp 4
 ret z
 cp 7
 jr nz,octaves
 ld a,c
 cp 72
 jp c,chime
octaves:
 ld a,(0x4006)
 and 1
 ld a,c
 jr z,lookup
 add a,12
 cp 97
 jp nc,octave_wrap
lookup:
 ld hl,0x0135
 rst 0x28
write_pitch:
 ld (ix+1),e
 ld (ix+2),d
 ld b,(ix+9)
 call 0x03fa
 jp both_pitch
 org 0x02dd
 jp stock_tick

 ; The main CPU RET at 8674 disables effect 0C. Disable its sound entry too.
 org 0x088e
 ret

 org 0x1b89
stock_tick:
 ld a,b
 cp 6
 jr nz,original
 ; A higher layer may change the FM patch. Invalidate our three IDs on
 ; overlap. The next note will reload its patch. Preserve the stock loop.
 ld a,(0x4100)
 cp 0xaa
 jr nz,original
 ld a,255
 ld (0x4111),a
 ld (0x4131),a
 ld (0x4151),a
original:
 ld a,(ix+0)
 jp 0x02e0
vibrato:
 ; SID $5201 skips vibrato on short events.
 ld a,(ix+19)
 and 31
 cp 6
 ret c
 ld a,c
 ld hl,0x0135
 rst 0x28
 ; E is the block/high byte. D holds the low F-number.
 ; Build checks every lead pitch for low-byte headroom.
 ld a,(0x4006)
 and 7
 ld hl,0x0e27
 rst 0x20
 add a,d
 ld d,a
 jp write_pitch

 org 0x0df9
voices:
 db 0,10,20,33,10,43,0,54,0,0,0,0,43


 org 0x088f
set_slide:
 sub 192
 ld (ix+20),a
 jp note

 org 0x0b07
lead:
 ld a,(ix+20)
 or a
 jp z,vibrato
 ld l,a
 ld h,0
 bit 7,a
 jr z,positive
 dec h
positive:
 ld e,(ix+2)
 ld d,(ix+1)
 add hl,de
 ld e,h
 ld d,l
 jp write_pitch

 org 0x0ba7
; Run one instrument step per PAL update. Pulse instruments use a
; continuous phase. Other instruments use the age since key-on.
timbre:
 ld a,(ix+17)
 or a
 jp z,sweep
 cp 20
 jp z,bass
 cp 33
 ret z
 jp transient

 org 0x0c67
; Select the lower/upper operator gains from an eight-byte row.
apply_width:
 add a,a
 add a,a
 add a,a
 rst 0x18
 ld a,0x40
 ld b,4
 jp pairs

 org 0x2f5a
reset_effects:
 xor a
 ld (ix+20),a
 ld (ix+21),a
 ret

 org 0x0008
both_on:
 call 0x03d9
 inc b
 inc b
 inc b
 jp 0x0413
both_pitch:
 inc b
 inc b
 inc b
 jp 0x041e

 org 0x1bc1
both_off:
 call 0x032d
 jp 0x0347

 org 0x0aa7
; HL points to interleaved lower/upper values, B counts register pairs.
pairs:
 add a,(ix+9)
 ld c,a
pair_loop:
 ld a,c
 ld (0x8000),a
 ld (0x8002),a
 ld a,(hl)
 inc hl
 ld (0x8001),a
 ld a,(hl)
 inc hl
 ld (0x8003),a
 ld a,c
 add a,4
 ld c,a
 djnz pair_loop
 ret

 org 0x0e6f
; After a jingle or reset, load common ratios and envelopes.
; During the song only levels and algorithms change between patches.
load_pair:
 ld c,a
 ld a,(ix+17)
 ld (ix+17),c
 inc a
 jr nz,levels
 ld a,(ix+9)
 or 240
 ld (ix+6),a
 ld hl,0x0e07
 ld a,0x30
 ld b,4
 call pairs
 ld a,0x50
 ld b,12
 call pairs
levels:
 ld a,(ix+17)
patch_at:
 ld hl,0x0e2f
 rst 0x18
 ld a,0x40
 ld b,4
 call pairs
 ld a,0xb0
 ld b,1
 jp pairs

 org 0x2e1a
; High bit denotes a packed pitch, bit 6 selects two or four rows.
; Other headers with an operand have their odd low bit cleared.
decode:
 call 0x051e
 bit 7,a
 jr nz,packed
 cp 0x40
 jr z,drum_token
 cp 0x50
 jr nc,long_token
 cp 0x40
 jr nc,ordinary
 cp 0x30
 jr nc,four_rows
 cp 0x2f
 jr z,six_rows
 cp 0x18
 jr c,ordinary
 cp 0x1f
 jr nc,ordinary
 and 7
 ld b,1
 jr embedded
six_rows:
 ld a,2
 ld b,5
 jr embedded
four_rows:
 and 15
 ld b,3
embedded:
 ld (ix+16),a
 ld a,b
 ret
ordinary:
 bit 0,a
 ret nz
 or 129
 ret
drum_token:
 ld (ix+16),3
 ld a,46
 ld b,3
 jr token_note
long_token:
 ld b,7
 cp 0x60
 jr nc,seven
 ld b,5
 add a,18
seven:
 sub 48
token_note:
 ld (ix+18),a
 ld a,b
 jr short_note
packed:
 ld c,a
 and 63
 add a,27
 ld (ix+18),a
 ld a,1
 bit 6,c
 jr z,short_note
 ld a,3
short_note:
 ld (ix+19),a
 ld (ix+3),a
 call both_off
 call reset_effects
 pop hl
 ld a,(ix+18)
 jp in_range

; A pitched onset, two noise ticks, then the instrument resumes.
transient:
 ld a,(ix+21)
 inc (ix+21)
 cp 1
 jr z,noise
 cp 3
 ret nz
 jp levels
noise:
 ld a,33
 jp patch_at

sweep:
 ld a,(ix+23)
 inc (ix+23)
 cp 13
 jr c,fold
 ld (ix+23),0
fold:
 cp 8
 jr c,forward
 ld c,a
 ld a,14
 sub c
forward:
 ld hl,0x0d07
 jp apply_width
bass:
 ld a,(ix+24)
 add a,22
 ld (ix+24),a
 rlca
 rlca
 rlca
 and 7
 ld hl,0x0d47
 jp apply_width

; SID $531B subtracts 256 from the frequency word per tick after
; three onset ticks. Both drum pitches use YM block 3.
falling:
 ld a,(ix+3)
 or a
 ret z
 ld a,(ix+21)
 cp 5
 ret c
 ld h,(ix+1)
 ld l,(ix+2)
 rrca
 ld de,94
 sbc hl,de
 ld a,h
 cp 0x18
 ret c
 jr nz,down
 ld a,l
 cp 95
 ret c
down:
 ld e,h
 ld d,l
 jp write_pitch
; Instrument 7, index 104. The octave lookup reads SID state.
chime:
 ld de,0x0300
 ld a,(0x4006)
 and 1
 jp nz,write_pitch
 ld de,0xe523
 jp write_pitch
tail_step:
 ld a,(ix+17)
 or a
 jp z,timbre
 jp modulate

 org 0x0d87
release_note:
 call tail_step
 jp both_off
select_pair:
 jp cached_pair
envelope:
 ; Per-instrument sustain and release. Leave the hardware envelope
 ; running when the two-tick noise portion changes back into tone.
 ld a,(ix+16)
 ld hl,0x0dc0
 rst 0x18
 ld a,0x80
 add a,(ix+9)
 ld b,4
env_loop:
 ld (0x8000),a
 ld (0x8002),a
 ld c,a
 ld a,(hl)
 ld (0x8001),a
 push bc
 pop bc
 ld (0x8003),a
 ld a,c
 add a,4
 djnz env_loop
 ret

 org 0x0c72
cached_pair:
 cp (ix+17)
 jr nz,reload
 ld a,(ix+16)
 cp (ix+25)
 ret z
 jp update_env
reload:
 call load_pair
 jp update_env

 org 0x0bb9
update_env:
 ld a,(ix+16)
 ld (ix+25),a
 jp envelope


 org 0x2f1c
; SID reads $54EA..$54FF for high bell octaves.
; C = source note. The pattern cursor identifies the two strikes.
octave_wrap:
 cp 98
 jr z,bell86
 ; Fold cursor into the 12-byte pitch table generated by the builder.
 ld a,(ix+13)
 ld b,a
 add a,38
 rrca
 rrca
 rrca
 xor b
 sub 2
 and 15
 ld hl,0x0db4
 rst 0x20
 ; Only offsets B8 and C8 change half-way through the bell.
 bit 7,a
 jp z,lookup
 and 127
 bit 1,(ix+3)
 jp nz,lookup
 cp 50
 jr z,chime
 ld a,27
 jp lookup
bell86:
 bit 4,(ix+4)
 ld a,69
 jp nz,lookup
 ld a,47
 sub (ix+8)
 jp lookup
