// SS4 Studios Hardware Trigger Node
const int TRIGGER_PIN = 2;
const int BUZZER_PIN = 8;
unsigned long lastTrigger = 0;

void setup() {
  Serial.begin(9600);
  pinMode(TRIGGER_PIN, INPUT_PULLUP);
  pinMode(BUZZER_PIN, OUTPUT);
  Serial.println("SS4_NODE_ONLINE");
}

void loop() {
  if (digitalRead(TRIGGER_PIN) == LOW && (millis() - lastTrigger > 1500)) {
    lastTrigger = millis();
    tone(BUZZER_PIN, 1200, 120);
    Serial.println("SS4_TRIGGER_ACTION");
  }
}
