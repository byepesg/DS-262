/*
 * Lector de tarjetas NFC/RFID para el sistema UCI.
 * Placa: Arduino Uno / Nano / Mega.  Modulo: RC522 (MFRC522).
 * Libreria: "MFRC522" (autor GithubCommunity) -> Herramientas > Administrar bibliotecas.
 *
 * Conexion RC522 -> Arduino Uno/Nano (alimentar el RC522 SOLO con 3.3 V):
 *   SDA(SS) -> D10      SCK  -> D13
 *   MOSI    -> D11      MISO -> D12
 *   RST     -> D9       GND  -> GND
 *   3.3V    -> 3.3V     IRQ  -> (sin conectar)
 * (En Arduino Mega: SCK=52, MOSI=51, MISO=50, SDA=53, RST=9.)
 *
 * Por el puerto USB envia una linea por lectura, a 9600 baudios:
 *   UID:04A3B2C1
 */
#include <SPI.h>
#include <MFRC522.h>

const byte PIN_SS = 10;
const byte PIN_RST = 9;
const unsigned long ESPERA_MISMA_TARJETA_MS = 1500;

MFRC522 lector(PIN_SS, PIN_RST);
String ultimoUid = "";
unsigned long ultimaLectura = 0;

void setup() {
  Serial.begin(9600);
  SPI.begin();
  lector.PCD_Init();
  Serial.println("LISTO");
}

void loop() {
  if (!lector.PICC_IsNewCardPresent() || !lector.PICC_ReadCardSerial()) {
    return;
  }
  String uid = "";
  for (byte i = 0; i < lector.uid.size; i++) {
    if (lector.uid.uidByte[i] < 0x10) uid += "0";
    uid += String(lector.uid.uidByte[i], HEX);
  }
  uid.toUpperCase();

  // evita repetir la misma lectura mientras la tarjeta sigue sobre el lector
  if (uid != ultimoUid || millis() - ultimaLectura > ESPERA_MISMA_TARJETA_MS) {
    Serial.print("UID:");
    Serial.println(uid);
    ultimoUid = uid;
    ultimaLectura = millis();
  }
  lector.PICC_HaltA();
  lector.PCD_StopCrypto1();
}
