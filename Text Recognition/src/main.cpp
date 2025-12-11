#include <WebServer.h>
#include <WiFi.h>
#include <esp32cam.h>
#include <SPI.h>
#include <Wire.h>

const char* WIFI_SSID = "netis_5AE373"; 
const char* WIFI_PASS = "06082006";  
WebServer server(80);

static auto loRes = esp32cam::Resolution::find(320, 240);
static auto midRes = esp32cam::Resolution::find(350, 530);
static auto hiRes = esp32cam::Resolution::find(800, 600);

void serveJpg()
{
  auto frame = esp32cam::capture();
  if (frame == nullptr) {
    Serial.println("CAPTURE FAIL");
    server.send(503, "", "");
    return;
  }
  Serial.printf("CAPTURE OK %dx%d %db\n", frame->getWidth(), frame->getHeight(),
                static_cast<int>(frame->size()));

  server.setContentLength(frame->size());
  server.send(200, "image/jpeg");
  WiFiClient client = server.client();
  frame->writeTo(client);
}

void handleJpgLo()
{
  if (!esp32cam::Camera.changeResolution(loRes)) {
    Serial.println("SET-LO-RES FAIL");
  }
  serveJpg();
}

void handleJpgHi()
{
  if (!esp32cam::Camera.changeResolution(hiRes)) {
    Serial.println("SET-HI-RES FAIL");
  }
  serveJpg();
}

void handleJpgMid()
{
  if (!esp32cam::Camera.changeResolution(midRes)) {
    Serial.println("SET-MID-RES FAIL");
  }
  serveJpg();
}

void setup() {
  Serial.begin(115200);
  Serial.println();

  {
    using namespace esp32cam;
    Config cfg;
    cfg.setPins(pins::AiThinker);
    cfg.setResolution(hiRes);
    cfg.setBufferCount(2);
    cfg.setJpeg(80);

    bool ok = Camera.begin(cfg);
    Serial.println(ok ? "CAMERA OK" : "CAMERA FAIL");
  }

  WiFi.persistent(false);  // Вимикає збереження конфігурації Wi-Fi для швидшого запуску
  WiFi.mode(WIFI_STA);    // Встановлює режим Station (підключення до Wi-Fi)
  WiFi.begin(WIFI_SSID, WIFI_PASS);  // Починає підключення до твоєї Wi-Fi

  while (WiFi.status() != WL_CONNECTED) {  // Чекає, доки не підключиться
    delay(500);
    Serial.print(".");
  }

  Serial.println("");
  Serial.println("Підключено до Wi-Fi!");
  Serial.print("IP-адреса: ");
  Serial.println(WiFi.localIP());  // Виводить IP, яку присвоїв роутер (наприклад, 192.168.1.100)

  server.on("/cam-lo.jpg", handleJpgLo);
  server.on("/cam-hi.jpg", handleJpgHi);
  server.on("/cam-mid.jpg", handleJpgMid);

  server.begin();
}

void loop() {
  server.handleClient();
}