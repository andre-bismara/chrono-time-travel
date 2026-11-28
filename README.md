# Ecos do Tempo / Echoes of Time

**Criado e programado por André Bismara** · *Created and programmed by André Bismara*

[🇧🇷 Português](#-português) · [🇺🇸 English](#-english)

**Download:** [ecos-do-tempo.zip](release/ecos-do-tempo.zip)

| ![Título](docs/titulo.png) | ![Diálogo](docs/dialogo.png) | ![Batalha](docs/batalha2.png) |
|---|---|---|

---

## 🇧🇷 Português

Uma pequena aventura **original** para Super Nintendo sobre viagem no tempo, inspirada nos RPGs clássicos do gênero.
Todos os textos do jogo estão em português do Brasil.

### História
O relógio da praça de Vila Aurora parou: o Devorador de Horas está roubando o tempo. Lia precisa
recuperar duas Engrenagens do Tempo, uma no passado e outra no futuro, e enfrentar a criatura na Torre do Tempo.

### Qual emulador usar
| Sistema | Recomendado |
|---|---|
| Windows, Linux, macOS | [Snes9x](https://github.com/snes9xgit/snes9x/releases) |
| Várias plataformas | [RetroArch](https://www.retroarch.com/) com o núcleo *Snes9x* ou *bsnes* |

A ROM foi testada automaticamente com os núcleos libretro **Snes9x 1.61** e **bsnes-mercury (balanced)** no Linux.
Outros emuladores e consoles reais não foram testados.

### Como rodar
1. Baixe e extraia `ecos-do-tempo.zip`.
2. No Snes9x: **File → Load Game** e escolha `ecos-do-tempo.sfc`.
3. No RetroArch: instale o núcleo, escolha **Load Content** e abra o arquivo.

### Controles (botões do SNES)
| Botão | Ação |
|---|---|
| START | Começar |
| Direcional | Andar / escolher na batalha |
| A | Falar, examinar, entrar em portal, confirmar (segure para acelerar o texto) |

As teclas do teclado correspondentes são definidas na configuração de controles do emulador.

### Dicas
- Fale primeiro com o Prof. Bento (no alto da vila). Para usar um portal, chegue perto e aperte A.
- Dona Rosa restaura PV e PM e completa suas poções.
- Cada vitória sobe um nível. Se perder, é só desafiar o inimigo de novo.
- O jogo é curto e não tem salvamento próprio: use o *save state* do emulador.

### Som
Músicas originais em estilo 8-bit (título, cada época, batalha e final) e efeitos sonoros. Verifique se o som do emulador está ligado.

---

## 🇺🇸 English

A short **original** time-travel adventure for the Super Nintendo, inspired by classic RPGs of the genre.
**The in-game text is in Brazilian Portuguese only.**

### Story
The clock in Vila Aurora's square has stopped: the Hour Devourer is stealing time. Lia must recover two
Time Gears, one in the past and one in the future, and face the creature in the Tower of Time.

### Which emulator to use
| System | Recommended |
|---|---|
| Windows, Linux, macOS | [Snes9x](https://github.com/snes9xgit/snes9x/releases) |
| Multi-platform | [RetroArch](https://www.retroarch.com/) with the *Snes9x* or *bsnes* core |

The ROM was tested automatically with the **Snes9x 1.61** and **bsnes-mercury (balanced)** libretro cores on Linux.
Other emulators and real hardware have not been tested.

### How to run
1. Download and extract `ecos-do-tempo.zip`.
2. In Snes9x: **File → Load Game** and choose `ecos-do-tempo.sfc`.
3. In RetroArch: install the core, choose **Load Content** and open the file.

### Controls (SNES buttons)
| Button | Action |
|---|---|
| START | Begin |
| D-pad | Walk / choose in battle |
| A | Talk, examine, use a portal, confirm (hold to speed up text) |

Keyboard keys for these buttons are set in the emulator's input settings.

### Walkthrough hints
- Talk to Professor Bento first (top of the village). To use a portal, stand next to it and press A.
- Battle menu: **Atacar** = Attack · **Pulso do Tempo** = Time Pulse (4 MP) · **Poção** = Potion (+30 HP).
  **PV** = HP, **PM** = MP, **Nível** = Level.
- Dona Rosa restores HP and MP and refills your potions.
- Each victory raises one level. If you lose, just challenge the enemy again.
- The game is short and has no in-game saving: use your emulator's save states.

### Sound
Original 8-bit style music (title, each era, battle and ending) and sound effects. Make sure sound is enabled in your emulator.

---

## Build from source / Compilar
Requires Python 3 with Pillow (tests only) and [cc65](https://cc65.github.io/).

```sh
python3 build.py                              # build/ecos-do-tempo.sfc
python3 tools/test_rom.py /path/to/snes9x_libretro.so   # full automated playthrough
```
