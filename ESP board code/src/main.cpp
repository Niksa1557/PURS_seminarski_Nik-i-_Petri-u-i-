#include <WiFi.h>
#include <HTTPClient.h>
#include <SPI.h>
#include <MFRC522.h>

#define SS_PIN  21  // SDA
#define RST_PIN 22

const char* ssid = "A35 korisnika Luka";
const char* password = "wifiluka";
const char* serverUrl = "http://10.60.194.45:5000/rfid";  // ipconfig naredba u powershell i prekopirat ip_v4 adresu ovjde http://{{ip_adresa}}:5000/rfid 

MFRC522 rfid(SS_PIN, RST_PIN);

void setup() {
  Serial.begin(115200);
  SPI.begin(); 
  rfid.PCD_Init(); 
  Serial.println("RFID Ready");

  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500); Serial.print(".");
  }
  Serial.println("\nConnected to WiFi");
}

void loop() {
  if (!rfid.PICC_IsNewCardPresent() || !rfid.PICC_ReadCardSerial()) {
    delay(100);
    return;
  }

  String uid = "";
  for (byte i = 0; i < rfid.uid.size; i++) {
    uid += String(rfid.uid.uidByte[i], HEX);
  }
  uid.toUpperCase();
  Serial.println("Card UID: " + uid);

  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(serverUrl);
    http.addHeader("Content-Type", "application/json");

    String payload = "{\"rfid\": \"" + uid + "\"}";
    int httpResponseCode = http.POST(payload);
    Serial.printf("Response Code: %d\n", httpResponseCode);
    http.end();
  }

  delay(2000);  // Prevent multiple reads
  rfid.PICC_HaltA();
  rfid.PCD_StopCrypto1();
}
