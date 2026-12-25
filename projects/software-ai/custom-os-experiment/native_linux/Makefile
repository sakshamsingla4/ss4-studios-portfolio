CC = gcc
CFLAGS = -O2 -Wall
LIBS = -lX11 -lXext -lXinerama -lm

all: bin/ss4-wm bin/ss4-panel

bin/ss4-wm: src/ss4_wm.c
	@mkdir -p bin
	$(CC) $(CFLAGS) src/ss4_wm.c -o bin/ss4-wm $(LIBS)

bin/ss4-panel: src/ss4_panel.c
	@mkdir -p bin
	$(CC) $(CFLAGS) src/ss4_panel.c -o bin/ss4-panel $(LIBS)

clean:
	rm -rf bin/ss4-wm bin/ss4-panel

.PHONY: all clean
