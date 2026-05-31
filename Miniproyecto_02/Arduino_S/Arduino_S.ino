
// arduino_slave.ino — Flash on Player 2's Arduino (COM6)

#include <Wire.h>

#define SLAVE_ADDR  0x08
#define CHUNK_SIZE  28

String pc_buf = "";

// ── Outgoing chunk queue (messages from PC → Master) ─────────────────────────
#define MAX_CHUNKS 64
String   out_chunks[MAX_CHUNKS];
volatile int out_head = 0;
volatile int out_tail = 0;

void enqueue_message(const String& msg) {
    int len = msg.length(), start = 0;
    while (start < len) {
        int end   = min(start + CHUNK_SIZE, len);
        bool last = (end >= len);
        String chunk = (last ? String("*") : String("+")) + msg.substring(start, end);
        int next = (out_head + 1) % MAX_CHUNKS;
        if (next != out_tail) {
            out_chunks[out_head] = chunk;
            out_head = next;
        }
        start = end;
    }
}

// ── Reassemble incoming chunks from Master ───────────────────────────────────
String incoming_buf = "";

void handle_incoming_chunk(const String& chunk) {
    if (chunk.length() == 0) return;
    char flag  = chunk[0];
    String data = chunk.substring(1);
    incoming_buf += data;
    if (flag == '*') {
        Serial.println(incoming_buf);
        incoming_buf = "";
    }
}

// ── I2C ISR: Master sent us a chunk ──────────────────────────────────────────
void on_receive(int n) {
    String chunk = "";
    while (Wire.available()) {
        char c = (char)Wire.read();
        chunk += c;
    }
    if (chunk.length() > 1) {
        handle_incoming_chunk(chunk);
        // ACK to PC after last chunk of a message
        if (chunk[0] == '*') Serial.println("ACK");
    }
}

// ── I2C ISR: Master polling → send next queued chunk ─────────────────────────
void on_request() {
    if (out_head != out_tail) {
        String chunk = out_chunks[out_tail];
        out_tail = (out_tail + 1) % MAX_CHUNKS;
        // Pad to CHUNK_SIZE+1 with nulls so Master knows where chunk ends
        while ((int)chunk.length() < CHUNK_SIZE + 1) chunk += '\0';
        Wire.write((const uint8_t*)chunk.c_str(), CHUNK_SIZE + 1);
    } else {
        // Nothing queued — send empty response
        byte empty[CHUNK_SIZE + 1];
        memset(empty, 0, sizeof(empty));
        Wire.write(empty, CHUNK_SIZE + 1);
    }
}

void setup() {
    Serial.begin(9600);
    Wire.begin(SLAVE_ADDR);
    Wire.setClock(50000);
    Wire.onReceive(on_receive);
    Wire.onRequest(on_request);
}

void loop() {
    while (Serial.available()) {
        char c = (char)Serial.read();
        if (c == '\n') {
            pc_buf.trim();
            if (pc_buf.length() > 0) {
                enqueue_message(pc_buf);
                Serial.println("ACK");
            }
            pc_buf = "";
        } else {
            pc_buf += c;
        }
    }
}
