
// arduino_master.ino — Flash on Player 1's Arduino (COM5)
//
// Wiring:
//   Master SDA (A4) ── Slave SDA (A4)
//   Master SCL (A5) ── Slave SCL (A5)
//   Master GND      ── Slave GND
//   4.7kΩ pull-ups on SDA and SCL to 5V
//
// Messages are variable length ASCII lines.
// Short messages (READY, GOT_READY, ATK:x, CHG:x) fit in one I2C packet.
// Long messages (TEAM:...) are split into 28-byte chunks and reassembled.

#include <Wire.h>

#define SLAVE_ADDR   0x08
#define POLL_MS      200
#define CHUNK_SIZE   28     // max I2C payload per transfer

String   pc_buf    = "";
uint32_t last_poll = 0;

// ── Outgoing chunk queue for long messages ────────────────────────────────────
// When a long message arrives from PC, we split it into chunks and send
// them one per poll cycle to avoid flooding I2C.
#define MAX_CHUNKS 64
String   out_chunks[MAX_CHUNKS];
int      out_head = 0;
int      out_tail = 0;

void enqueue_message(const String& msg) {
    // Split msg into CHUNK_SIZE pieces, prefix last chunk with '*' to mark end
    int len   = msg.length();
    int start = 0;
    while (start < len) {
        int end    = min(start + CHUNK_SIZE, len);
        bool last  = (end >= len);
        String chunk = (last ? String("*") : String("+")) + msg.substring(start, end);
        int next = (out_head + 1) % MAX_CHUNKS;
        if (next != out_tail) {
            out_chunks[out_head] = chunk;
            out_head = next;
        }
        start = end;
    }
}

// ── Reassemble chunks received from Slave ────────────────────────────────────
String incoming_buf = "";

void handle_incoming_chunk(const String& chunk) {
    if (chunk.length() == 0) return;
    char flag = chunk[0];
    String data = chunk.substring(1);
    incoming_buf += data;
    if (flag == '*') {
        // Last chunk — full message ready
        Serial.println(incoming_buf);
        incoming_buf = "";
    }
    // '+' means more chunks coming
}

// ── Send one chunk from queue to Slave ───────────────────────────────────────
void send_next_chunk() {
    if (out_head == out_tail) return;  // nothing queued
    String chunk = out_chunks[out_tail];
    out_tail = (out_tail + 1) % MAX_CHUNKS;

    for (int attempt = 0; attempt < 3; attempt++) {
        Wire.beginTransmission(SLAVE_ADDR);
        Wire.write((const uint8_t*)chunk.c_str(), chunk.length());
        if (Wire.endTransmission() == 0) {
            // ACK to PC only after last chunk of a message
            if (chunk[0] == '*') Serial.println("ACK");
            return;
        }
        delay(20);
    }
    Serial.println("ERR:I2C send failed");
}

// ── Poll Slave for incoming chunk ─────────────────────────────────────────────
void poll_slave() {
    Wire.requestFrom((uint8_t)SLAVE_ADDR, (uint8_t)CHUNK_SIZE + 1);
    String chunk = "";
    while (Wire.available()) {
        char c = (char)Wire.read();
        if (c == '\0') break;
        chunk += c;
    }
    if (chunk.length() > 1) {   // flag byte + at least 1 data byte
        handle_incoming_chunk(chunk);
    }
}

void setup() {
    Serial.begin(9600);
    Wire.begin();
    Wire.setClock(50000);
}

void loop() {
    // ── Read line from PC ─────────────────────────────────────────────────────
    while (Serial.available()) {
        char c = (char)Serial.read();
        if (c == '\n') {
            pc_buf.trim();
            if (pc_buf.length() > 0) {
                enqueue_message(pc_buf);
            }
            pc_buf = "";
        } else {
            pc_buf += c;
        }
    }

    // ── Poll + send on timer ──────────────────────────────────────────────────
    uint32_t now = millis();
    if (now - last_poll >= POLL_MS) {
        last_poll = now;
        send_next_chunk();   // send one chunk per cycle (if any queued)
        poll_slave();        // check for incoming from Slave
    }
}
