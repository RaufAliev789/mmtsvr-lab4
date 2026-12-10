// ---------------------------------------------------------------------------
// Лабораторная работа №4 «Формирование изображения трехмерной поверхности»
// Вариант 1: язык C++, модели отражения Ламберта / Фонга / Торренса-Сперроу,
// вывод изображения в файл .bmp, экспорт оболочки в STL / OBJ / PLY (ASCII).
//
// Программа:
//   1) читает карту глубины из бинарного файла (Height, Width, double-массив);
//   2) строит по ней триангулированную оболочку с усреднёнными нормалями;
//   3) освещает поверхность одной из трёх моделей отражения (выбор в JSON);
//   4) рендерит изображение программным растеризатором и пишет .bmp;
//   5) экспортирует оболочку в stl/obj/ply по параметрам JSON.
//
// Сборка:  g++ -O2 -std=c++17 main.cpp -o lab4
// Запуск:  ./lab4 config/lambert.json
// ---------------------------------------------------------------------------
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

static const double PI = 3.14159265358979323846;
static const double EPS = 1e-12;

// ===========================================================================
// Векторная алгебра
// ===========================================================================
struct Vec3 {
    double x = 0, y = 0, z = 0;
    Vec3() = default;
    Vec3(double X, double Y, double Z) : x(X), y(Y), z(Z) {}
};

static Vec3 operator+(const Vec3& a, const Vec3& b) {
    return {a.x + b.x, a.y + b.y, a.z + b.z};
}
static Vec3 operator-(const Vec3& a, const Vec3& b) {
    return {a.x - b.x, a.y - b.y, a.z - b.z};
}
static Vec3 operator*(const Vec3& a, double s) { return {a.x * s, a.y * s, a.z * s}; }
static double dot(const Vec3& a, const Vec3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static Vec3 cross(const Vec3& a, const Vec3& b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
static double length(const Vec3& a) { return std::sqrt(dot(a, a)); }
static Vec3 normalize(const Vec3& a) {
    double l = length(a);
    if (l < EPS) return {0, 0, 1};
    return a * (1.0 / l);
}
static double clamp01(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }

// ===========================================================================
// Карта глубины и оболочка
// ===========================================================================
struct DepthMap {
    int width = 0, height = 0;
    std::vector<double> data;  // height строк по width элементов

    double at(int row, int col) const { return data[(size_t)row * width + col]; }
};

// Индексированная треугольная оболочка: общие вершины + нормали в вершинах.
struct Mesh {
    std::vector<Vec3> pos;
    std::vector<Vec3> nrm;
    std::vector<int> idx;  // по 3 индекса на треугольник

    size_t triangles() const { return idx.size() / 3; }
};

// Заголовок карты не описан в методичке, поэтому тип Height/Width
// определяется по размеру файла: 8 байт (2 x int32) или 16 байт.
static bool loadDepthMap(const std::string& path, DepthMap& map) {
    std::ifstream in(path, std::ios::binary | std::ios::ate);
    if (!in) {
        std::cerr << "Не удалось открыть файл " << path << "\n";
        return false;
    }
    const std::streamoff fileSize = in.tellg();
    in.seekg(0);

    unsigned char header[16] = {};
    in.read(reinterpret_cast<char*>(header), std::min<std::streamoff>(16, fileSize));

    int32_t h32 = 0, w32 = 0;
    std::memcpy(&h32, header, 4);
    std::memcpy(&w32, header + 4, 4);
    double hd = 0, wd = 0;
    std::memcpy(&hd, header, 8);
    std::memcpy(&wd, header + 8, 8);
    int64_t h64 = 0, w64 = 0;
    std::memcpy(&h64, header, 8);
    std::memcpy(&w64, header + 8, 8);

    auto fits = [&](long long h, long long w, int headerBytes) {
        return h > 0 && w > 0 && h < 100000 && w < 100000 &&
               headerBytes + h * w * 8LL == fileSize;
    };

    int headerBytes = 0;
    if (fits(h32, w32, 8)) {
        map.height = h32; map.width = w32; headerBytes = 8;
    } else if (fits((long long)hd, (long long)wd, 16) && hd == std::floor(hd)) {
        map.height = (int)hd; map.width = (int)wd; headerBytes = 16;
    } else if (fits(h64, w64, 16)) {
        map.height = (int)h64; map.width = (int)w64; headerBytes = 16;
    } else {
        std::cerr << "Не удалось распознать заголовок (размер "
                  << fileSize << " байт)\n";
        return false;
    }

    map.data.resize((size_t)map.width * map.height);
    in.seekg(headerBytes);
    in.read(reinterpret_cast<char*>(map.data.data()), map.data.size() * sizeof(double));
    if (!in) {
        std::cerr << "Файл обрезан: прочитано меньше "
                  << map.data.size() << " значений\n";
        return false;
    }
    std::cout << "Карта глубины: " << map.width << " x " << map.height
              << " (заголовок " << headerBytes << " байт)\n";
    return true;
}

// Минимум/максимум по ненулевым значениям (ноль — фон).
static void depthRange(const DepthMap& map, double& dMin, double& dMax, size_t& valid) {
    dMin = 1e300; dMax = -1e300; valid = 0;
    for (double d : map.data) {
        if (d == 0.0 || !std::isfinite(d)) continue;
        dMin = std::min(dMin, d);
        dMax = std::max(dMax, d);
        ++valid;
    }
    if (valid == 0) { dMin = dMax = 0; }
}

// Построение оболочки по регулярной сетке. Ячейка 2x2 даёт два треугольника,
// на краю (одна фоновая точка) — один; при двух и более фоновых — пропуск.
static Mesh buildMesh(const DepthMap& map, double zScale, bool invert) {
    Mesh mesh;
    double dMin, dMax; size_t valid;
    depthRange(map, dMin, dMax, valid);
    const double base = invert ? dMax : dMin;
    const double sign = invert ? -1.0 : 1.0;

    auto point = [&](int i, int j) {
        Vec3 p;
        p.x = (double)j - map.width * 0.5;
        p.y = map.height * 0.5 - (double)i;
        p.z = sign * (map.at(i, j) - base) * zScale;
        return p;
    };
    auto ok = [&](int i, int j) {
        double d = map.at(i, j);
        return d != 0.0 && std::isfinite(d);
    };

    std::vector<int> grid((size_t)map.width * map.height, -1);
    for (int i = 0; i < map.height; ++i)
        for (int j = 0; j < map.width; ++j)
            if (ok(i, j)) {
                grid[(size_t)i * map.width + j] = (int)mesh.pos.size();
                mesh.pos.push_back(point(i, j));
            }

    auto gi = [&](int i, int j) { return grid[(size_t)i * map.width + j]; };
    auto tri = [&](int a, int b, int c) {
        mesh.idx.push_back(a); mesh.idx.push_back(b); mesh.idx.push_back(c);
    };

    for (int i = 0; i + 1 < map.height; ++i) {
        for (int j = 0; j + 1 < map.width; ++j) {
            int a = gi(i, j), b = gi(i, j + 1), c = gi(i + 1, j), d = gi(i + 1, j + 1);
            int cnt = (a >= 0) + (b >= 0) + (c >= 0) + (d >= 0);
            // обход против часовой стрелки при взгляде со стороны +Z
            if (cnt == 4) {
                tri(a, c, b);
                tri(b, c, d);
            } else if (cnt == 3) {
                if (a < 0)      tri(b, c, d);
                else if (b < 0) tri(a, c, d);
                else if (c < 0) tri(a, d, b);
                else            tri(a, c, b);
            }
        }
    }

    // Усреднение нормалей по смежным граням (сглаженное освещение).
    mesh.nrm.assign(mesh.pos.size(), Vec3(0, 0, 0));
    for (size_t t = 0; t < mesh.triangles(); ++t) {
        int i0 = mesh.idx[3 * t], i1 = mesh.idx[3 * t + 1], i2 = mesh.idx[3 * t + 2];
        Vec3 fn = cross(mesh.pos[i1] - mesh.pos[i0], mesh.pos[i2] - mesh.pos[i0]);
        if (length(fn) < EPS) fn = Vec3(0, 0, 1);
        mesh.nrm[i0] = mesh.nrm[i0] + fn;
        mesh.nrm[i1] = mesh.nrm[i1] + fn;
        mesh.nrm[i2] = mesh.nrm[i2] + fn;
    }
    for (Vec3& n : mesh.nrm) n = normalize(n);
    return mesh;
}

// ===========================================================================
// Экспорт оболочки: STL (ASCII), OBJ (ASCII), PLY (ASCII)
// ===========================================================================
static bool exportSTL(const std::string& path, const Mesh& m, const std::string& name) {
    FILE* f = std::fopen(path.c_str(), "w");
    if (!f) {
        std::cerr << "Не удалось создать " << path << "\n";
        return false;
    }
    std::fprintf(f, "solid %s\n", name.c_str());
    for (size_t t = 0; t < m.triangles(); ++t) {
        const Vec3& a = m.pos[m.idx[3 * t]];
        const Vec3& b = m.pos[m.idx[3 * t + 1]];
        const Vec3& c = m.pos[m.idx[3 * t + 2]];
        Vec3 n = normalize(cross(b - a, c - a));  // нормаль грани для STL
        std::fprintf(f, "  facet normal %e %e %e\n", n.x, n.y, n.z);
        std::fprintf(f, "    outer loop\n");
        std::fprintf(f, "      vertex %e %e %e\n", a.x, a.y, a.z);
        std::fprintf(f, "      vertex %e %e %e\n", b.x, b.y, b.z);
        std::fprintf(f, "      vertex %e %e %e\n", c.x, c.y, c.z);
        std::fprintf(f, "    endloop\n");
        std::fprintf(f, "  endfacet\n");
    }
    std::fprintf(f, "endsolid %s\n", name.c_str());
    std::fclose(f);
    std::cout << "Сохранено " << m.triangles() << " треугольников в "
              << path << " (STL)\n";
    return true;
}

static bool exportOBJ(const std::string& path, const Mesh& m, const std::string& name) {
    std::ofstream f(path);
    if (!f) {
        std::cerr << "Не удалось создать " << path << "\n";
        return false;
    }
    f << "# " << name << " (Lab 4, variant 1)\n";
    f << "# vertices: " << m.pos.size() << ", triangles: " << m.triangles() << "\n";
    for (const Vec3& p : m.pos) f << "v " << p.x << ' ' << p.y << ' ' << p.z << "\n";
    for (const Vec3& n : m.nrm) f << "vn " << n.x << ' ' << n.y << ' ' << n.z << "\n";
    for (size_t t = 0; t < m.triangles(); ++t) {
        int a = m.idx[3 * t] + 1, b = m.idx[3 * t + 1] + 1, c = m.idx[3 * t + 2] + 1;
        f << "f " << a << "//" << a << ' ' << b << "//" << b << ' ' << c << "//" << c << "\n";
    }
    std::cout << "Сохранено " << m.triangles() << " треугольников в "
              << path << " (OBJ)\n";
    return true;
}

static bool exportPLY(const std::string& path, const Mesh& m, const std::string& name) {
    std::ofstream f(path);
    if (!f) {
        std::cerr << "Не удалось создать " << path << "\n";
        return false;
    }
    f << "ply\nformat ascii 1.0\ncomment " << name << " (Lab 4, variant 1)\n";
    f << "element vertex " << m.pos.size() << "\n";
    f << "property float x\nproperty float y\nproperty float z\n";
    f << "property float nx\nproperty float ny\nproperty float nz\n";
    f << "element face " << m.triangles() << "\nproperty list uchar int vertex_index\n";
    f << "end_header\n";
    for (size_t i = 0; i < m.pos.size(); ++i)
        f << m.pos[i].x << ' ' << m.pos[i].y << ' ' << m.pos[i].z << ' '
          << m.nrm[i].x << ' ' << m.nrm[i].y << ' ' << m.nrm[i].z << "\n";
    for (size_t t = 0; t < m.triangles(); ++t)
        f << "3 " << m.idx[3 * t] << ' ' << m.idx[3 * t + 1]
          << ' ' << m.idx[3 * t + 2] << "\n";
    std::cout << "Сохранено " << m.triangles() << " треугольников в "
              << path << " (PLY)\n";
    return true;
}

// ===========================================================================
// Растровое изображение и запись BMP (24 бита)
// ===========================================================================
struct Image {
    int w = 0, h = 0;
    std::vector<unsigned char> rgb;  // 3 байта на пиксель: R, G, B
    Image() = default;
    Image(int W, int H, const Vec3& bg) : w(W), h(H), rgb((size_t)W * H * 3) { fill(bg); }
    void fill(const Vec3& c) {
        unsigned char r = (unsigned char)(clamp01(c.x) * 255 + 0.5);
        unsigned char g = (unsigned char)(clamp01(c.y) * 255 + 0.5);
        unsigned char b = (unsigned char)(clamp01(c.z) * 255 + 0.5);
        for (size_t i = 0; i < rgb.size(); i += 3) {
            rgb[i] = r; rgb[i + 1] = g; rgb[i + 2] = b;
        }
    }
    void set(int x, int y, const Vec3& c) {
        if (x < 0 || y < 0 || x >= w || y >= h) return;
        size_t i = ((size_t)y * w + x) * 3;
        rgb[i]     = (unsigned char)(clamp01(c.x) * 255 + 0.5);
        rgb[i + 1] = (unsigned char)(clamp01(c.y) * 255 + 0.5);
        rgb[i + 2] = (unsigned char)(clamp01(c.z) * 255 + 0.5);
    }
};

static void put32(std::ofstream& f, uint32_t v) {
    unsigned char b[4] = {(unsigned char)(v), (unsigned char)(v >> 8),
                          (unsigned char)(v >> 16), (unsigned char)(v >> 24)};
    f.write(reinterpret_cast<char*>(b), 4);
}
static void put16(std::ofstream& f, uint16_t v) {
    unsigned char b[2] = {(unsigned char)(v), (unsigned char)(v >> 8)};
    f.write(reinterpret_cast<char*>(b), 2);
}

static bool saveBMP(const std::string& path, const Image& img) {
    std::ofstream f(path, std::ios::binary);
    if (!f) {
        std::cerr << "Не удалось создать " << path << "\n";
        return false;
    }
    const int rowBytes = (img.w * 3 + 3) & ~3;
    const uint32_t dataSize = (uint32_t)rowBytes * img.h;
    const uint32_t fileSize = 54 + dataSize;

    f.put('B'); f.put('M');
    put32(f, fileSize); put32(f, 0); put32(f, 54);
    put32(f, 40); put32(f, img.w); put32(f, img.h);
    put16(f, 1); put16(f, 24); put32(f, 0); put32(f, dataSize);
    put32(f, 2835); put32(f, 2835); put32(f, 0); put32(f, 0);

    std::vector<unsigned char> row((size_t)rowBytes, 0);
    for (int y = img.h - 1; y >= 0; --y) {  // BMP хранится снизу вверх
        for (int x = 0; x < img.w; ++x) {
            size_t s = ((size_t)y * img.w + x) * 3;
            row[(size_t)x * 3]     = img.rgb[s + 2];  // B
            row[(size_t)x * 3 + 1] = img.rgb[s + 1];  // G
            row[(size_t)x * 3 + 2] = img.rgb[s];      // R
        }
        f.write(reinterpret_cast<char*>(row.data()), rowBytes);
    }
    std::cout << "Изображение сохранено: " << path
              << " (" << img.w << "x" << img.h << ")\n";
    return true;
}

// ===========================================================================
// Минимальный разбор JSON (без сторонних библиотек)
// ===========================================================================
struct Json {
    enum Type { NUL, BOOL, NUM, STR, ARR, OBJ } type = NUL;
    bool b = false;
    double num = 0;
    std::string str;
    std::vector<Json> arr;
    std::map<std::string, Json> obj;

    const Json& operator[](const std::string& k) const {
        auto it = obj.find(k);
        if (it != obj.end()) return it->second;
        static const Json nullValue;
        return nullValue;
    }
    bool has(const std::string& k) const { return obj.find(k) != obj.end(); }
    double asNum(double def = 0) const { return type == NUM ? num : def; }
    std::string asStr(const std::string& def = "") const { return type == STR ? str : def; }
    bool asBool(bool def = false) const { return type == BOOL ? b : def; }
};

class JsonParser {
public:
    explicit JsonParser(const std::string& s) : s_(s) {}
    Json parse() { skipWs(); Json v = parseValue(); skipWs(); return v; }

private:
    const std::string& s_;
    size_t i_ = 0;

    void skipWs() {
        while (i_ < s_.size() && (s_[i_] == ' ' || s_[i_] == '\t' ||
                                  s_[i_] == '\n' || s_[i_] == '\r')) ++i_;
    }
    char peek() const { return i_ < s_.size() ? s_[i_] : '\0'; }
    void expect(char c) {
        skipWs();
        if (peek() != c)
            throw std::runtime_error(std::string("JSON: ожидался '") + c + "'");
        ++i_;
    }
    Json parseValue() {
        skipWs();
        char c = peek();
        if (c == '{') return parseObject();
        if (c == '[') return parseArray();
        if (c == '"') { Json v; v.type = Json::STR; v.str = parseString(); return v; }
        if (c == 't' || c == 'f') return parseBool();
        if (c == 'n') return parseNull();
        return parseNumber();
    }
    Json parseObject() {
        Json v; v.type = Json::OBJ;
        expect('{');
        skipWs();
        if (peek() == '}') { ++i_; return v; }
        while (true) {
            skipWs();
            std::string key = parseString();
            expect(':');
            v.obj[key] = parseValue();
            skipWs();
            if (peek() == ',') { ++i_; continue; }
            expect('}');
            break;
        }
        return v;
    }
    Json parseArray() {
        Json v; v.type = Json::ARR;
        expect('[');
        skipWs();
        if (peek() == ']') { ++i_; return v; }
        while (true) {
            v.arr.push_back(parseValue());
            skipWs();
            if (peek() == ',') { ++i_; continue; }
            expect(']');
            break;
        }
        return v;
    }
    Json parseBool() {
        Json v; v.type = Json::BOOL;
        if (s_.compare(i_, 4, "true") == 0) { v.b = true; i_ += 4; }
        else { v.b = false; i_ += 5; }
        return v;
    }
    Json parseNull() { i_ += 4; return Json(); }
    Json parseNumber() {
        size_t start = i_;
        if (peek() == '-') ++i_;
        while (i_ < s_.size() &&
               (std::isdigit((unsigned char)s_[i_]) || s_[i_] == '.' ||
                s_[i_] == 'e' || s_[i_] == 'E' ||
                s_[i_] == '+' || s_[i_] == '-')) ++i_;
        Json v; v.type = Json::NUM;
        v.num = std::stod(s_.substr(start, i_ - start));
        return v;
    }
    static void appendUtf8(std::string& out, unsigned code) {
        if (code < 0x80) out += (char)code;
        else if (code < 0x800) {
            out += (char)(0xC0 | (code >> 6));
            out += (char)(0x80 | (code & 0x3F));
        } else {
            out += (char)(0xE0 | (code >> 12));
            out += (char)(0x80 | ((code >> 6) & 0x3F));
            out += (char)(0x80 | (code & 0x3F));
        }
    }
    std::string parseString() {
        expect('"');
        std::string out;
        while (i_ < s_.size()) {
            char c = s_[i_++];
            if (c == '"') break;
            if (c != '\\') { out += c; continue; }
            char e = s_[i_++];
            switch (e) {
                case 'n': out += '\n'; break;
                case 't': out += '\t'; break;
                case 'r': out += '\r'; break;
                case 'b': out += '\b'; break;
                case 'f': out += '\f'; break;
                case '/': out += '/'; break;
                case '\\': out += '\\'; break;
                case '"': out += '"'; break;
                case 'u': {
                    unsigned code = (unsigned)std::stoul(s_.substr(i_, 4), nullptr, 16);
                    i_ += 4;
                    appendUtf8(out, code);
                    break;
                }
                default: out += e; break;
            }
        }
        return out;
    }
};

static Vec3 jsonVec(const Json& j, const Vec3& def) {
    if (j.type == Json::ARR && j.arr.size() >= 3)
        return Vec3(j.arr[0].asNum(def.x), j.arr[1].asNum(def.y), j.arr[2].asNum(def.z));
    return def;
}

// ===========================================================================
// Освещение: модели Ламберта, Фонга, Торренса-Сперроу
// ===========================================================================
enum ModelType { MODEL_LAMBERT, MODEL_PHONG, MODEL_TORRANCE };

struct Material {
    Vec3 albedo{0.62, 0.72, 0.86};
    double ambient = 0.15;
    double diffuse = 0.65;
    double specular = 0.9;
    double shininess = 60.0;
    double f0 = 0.05;
    double roughness = 0.28;
};

struct Light {
    // направление распространения лучей
    Vec3 direction{-0.4, -0.5, -0.6};
    Vec3 color{1.0, 0.98, 0.94};
    double intensity = 1.15;
};

struct Camera {
    Vec3 pos, target, up{0, 1, 0};
    double fovY = 38.0;
    double nearZ = 1.0;
};

// Освещённость точки поверхности для выбранной модели отражения.
static Vec3 shade(const Vec3& nIn, const Vec3& P, const Vec3& camPos,
                  const Light& light, const Material& m, ModelType model) {
    // направление на наблюдателя
    Vec3 V = normalize(camPos - P);
    Vec3 N = normalize(nIn);
    if (dot(N, V) < 0) N = N * -1.0;        // двусторонняя поверхность
    // направление на источник света
    Vec3 L = normalize(light.direction * -1.0);
    double NdL = std::max(0.0, dot(N, L));
    double NdV = std::max(1e-6, dot(N, V));

    double spec = 0.0;
    if (model == MODEL_PHONG) {
        Vec3 R = normalize(N * (2.0 * NdL) - L);  // R = 2(N.L)N - L
        double RdV = std::max(0.0, dot(R, V));
        spec = m.specular * std::pow(RdV, m.shininess);
    } else if (model == MODEL_TORRANCE) {
        Vec3 H = normalize(L + V);
        double NdH = std::max(0.0, dot(N, H));
        double VdH = std::max(1e-6, dot(V, H));
        double c2 = std::max(1e-6, NdH * NdH);
        double tan2 = (1.0 - c2) / c2;
        double m2 = std::max(1e-4, m.roughness * m.roughness);
        double D = std::exp(-tan2 / m2) / (PI * m2 * c2 * c2);  // Бекман
        double G = std::min(1.0, std::min(2.0 * NdH * NdV / VdH,
                                          2.0 * NdH * NdL / VdH));
        double F = m.f0 + (1.0 - m.f0) * std::pow(1.0 - VdH, 5.0);  // Шлик
        double denom = 4.0 * NdL * NdV;
        if (NdL > 0 && denom > 1e-6) spec = m.specular * (F * D * G / denom);
        spec = std::min(spec, 20.0);
    }

    Vec3 lc = light.color * light.intensity;
    Vec3 diff = m.albedo * (m.diffuse * NdL);
    Vec3 amb = m.albedo * m.ambient;
    Vec3 col;
    col.x = amb.x + lc.x * (diff.x + spec);
    col.y = amb.y + lc.y * (diff.y + spec);
    col.z = amb.z + lc.z * (diff.z + spec);
    return col;
}

// ===========================================================================
// Программный растеризатор
// ===========================================================================
static double edgeFn(const Vec3& a, const Vec3& b, double px, double py) {
    return (b.x - a.x) * (py - a.y) - (b.y - a.y) * (px - a.x);
}

static void drawLine(Image& img, double x0, double y0, double x1, double y1, const Vec3& c) {
    double dx = x1 - x0, dy = y1 - y0;
    int steps = (int)std::max(std::fabs(dx), std::fabs(dy));
    if (steps <= 0) { img.set((int)x0, (int)y0, c); return; }
    for (int s = 0; s <= steps; ++s) {
        double t = (double)s / steps;
        img.set((int)std::lround(x0 + dx * t), (int)std::lround(y0 + dy * t), c);
    }
}

// Проекция мировых координат в экранные для текущей камеры.
struct Projector {
    Vec3 pos, fwd, right, upv;
    double tx, ty;
    int w, h;

    Projector(const Camera& cam, int W, int H) : pos(cam.pos), w(W), h(H) {
        fwd = normalize(cam.target - cam.pos);
        right = normalize(cross(fwd, cam.up));
        upv = cross(right, fwd);
        ty = std::tan(cam.fovY * 0.5 * PI / 180.0);
        tx = ty * (double)W / (double)H;
    }
    bool project(const Vec3& p, double& sx, double& sy, double& z) const {
        Vec3 d = p - pos;
        double xv = dot(d, right), yv = dot(d, upv), zv = dot(d, fwd);
        if (zv <= 1e-4) return false;
        double xndc = xv / (zv * tx);
        double yndc = yv / (zv * ty);
        sx = (xndc * 0.5 + 0.5) * w;
        sy = (1.0 - (yndc * 0.5 + 0.5)) * h;
        z = zv;
        return true;
    }
};

static void renderShaded(const Mesh& mesh, const Camera& cam, const Light& light,
                         const Material& mat, ModelType model, Image& img) {
    Projector proj(cam, img.w, img.h);
    std::vector<double> zbuf((size_t)img.w * img.h, 1e18);

    // Экранные координаты всех вершин
    std::vector<double> sx(mesh.pos.size()), sy(mesh.pos.size()), sz(mesh.pos.size());
    std::vector<char> vis(mesh.pos.size(), 0);
    for (size_t i = 0; i < mesh.pos.size(); ++i)
        vis[i] = proj.project(mesh.pos[i], sx[i], sy[i], sz[i]) ? 1 : 0;

    for (size_t t = 0; t < mesh.triangles(); ++t) {
        int i0 = mesh.idx[3 * t], i1 = mesh.idx[3 * t + 1], i2 = mesh.idx[3 * t + 2];
        if (!vis[i0] || !vis[i1] || !vis[i2]) continue;
        Vec3 p0{sx[i0], sy[i0], 0}, p1{sx[i1], sy[i1], 0}, p2{sx[i2], sy[i2], 0};
        double area = edgeFn(p0, p1, p2.x, p2.y);
        if (std::fabs(area) < 1e-9) continue;

        int minx = (int)std::floor(std::min({p0.x, p1.x, p2.x}));
        int maxx = (int)std::ceil(std::max({p0.x, p1.x, p2.x}));
        int miny = (int)std::floor(std::min({p0.y, p1.y, p2.y}));
        int maxy = (int)std::ceil(std::max({p0.y, p1.y, p2.y}));
        minx = std::max(minx, 0); miny = std::max(miny, 0);
        maxx = std::min(maxx, img.w - 1); maxy = std::min(maxy, img.h - 1);

        for (int y = miny; y <= maxy; ++y) {
            for (int x = minx; x <= maxx; ++x) {
                double px = x + 0.5, py = y + 0.5;
                double l0 = edgeFn(p1, p2, px, py) / area;
                double l1 = edgeFn(p2, p0, px, py) / area;
                double l2 = edgeFn(p0, p1, px, py) / area;
                if (l0 < 0 || l1 < 0 || l2 < 0) continue;

                // перспективно-корректная интерполяция атрибутов
                double iz = l0 / sz[i0] + l1 / sz[i1] + l2 / sz[i2];
                if (iz <= 0) continue;
                double z = 1.0 / iz;
                size_t zi = (size_t)y * img.w + x;
                if (z >= zbuf[zi]) continue;

                double a0 = (l0 / sz[i0]) / iz;
                double a1 = (l1 / sz[i1]) / iz;
                double a2 = (l2 / sz[i2]) / iz;
                Vec3 P = mesh.pos[i0] * a0 + mesh.pos[i1] * a1 + mesh.pos[i2] * a2;
                Vec3 N = normalize(mesh.nrm[i0] * a0 + mesh.nrm[i1] * a1 + mesh.nrm[i2] * a2);
                Vec3 c = shade(N, P, cam.pos, light, mat, model);
                zbuf[zi] = z;
                img.set(x, y, c);
            }
        }
    }
}

static void renderWireframe(const Mesh& mesh, const Camera& cam, const Vec3& bg, Image& img) {
    Projector proj(cam, img.w, img.h);
    std::vector<double> sx(mesh.pos.size()), sy(mesh.pos.size()), sz(mesh.pos.size());
    std::vector<char> vis(mesh.pos.size(), 0);
    for (size_t i = 0; i < mesh.pos.size(); ++i)
        vis[i] = proj.project(mesh.pos[i], sx[i], sy[i], sz[i]) ? 1 : 0;

    img.fill(bg);
    Vec3 lineColor{0.20, 0.28, 0.42};
    for (size_t t = 0; t < mesh.triangles(); ++t) {
        int i0 = mesh.idx[3 * t], i1 = mesh.idx[3 * t + 1], i2 = mesh.idx[3 * t + 2];
        if (!vis[i0] || !vis[i1] || !vis[i2]) continue;
        drawLine(img, sx[i0], sy[i0], sx[i1], sy[i1], lineColor);
        drawLine(img, sx[i1], sy[i1], sx[i2], sy[i2], lineColor);
        drawLine(img, sx[i2], sy[i2], sx[i0], sy[i0], lineColor);
    }
}

static void renderWithNormals(const Mesh& mesh, const Camera& cam, const Light& light,
                              const Material& mat, ModelType model, Image& img) {
    renderShaded(mesh, cam, light, mat, model, img);
    Projector proj(cam, img.w, img.h);
    double lo = 1e300, hi = -1e300;
    for (const Vec3& p : mesh.pos) { lo = std::min(lo, p.z); hi = std::max(hi, p.z); }
    double len = std::max(2.0, (hi - lo) * 0.8);
    Vec3 red{0.85, 0.10, 0.10};
    size_t step = std::max<size_t>(1, mesh.triangles() / 1500);
    for (size_t t = 0; t < mesh.triangles(); t += step) {
        int i0 = mesh.idx[3 * t], i1 = mesh.idx[3 * t + 1], i2 = mesh.idx[3 * t + 2];
        Vec3 c = (mesh.pos[i0] + mesh.pos[i1] + mesh.pos[i2]) * (1.0 / 3.0);
        Vec3 n = normalize(mesh.nrm[i0] + mesh.nrm[i1] + mesh.nrm[i2]);
        double x0, y0, z0, x1, y1, z1;
        if (!proj.project(c, x0, y0, z0)) continue;
        if (!proj.project(c + n * len, x1, y1, z1)) continue;
        drawLine(img, x0, y0, x1, y1, red);
    }
}

// ===========================================================================
// Сборка сцены и точка входа
// ===========================================================================
struct Bounds {
    Vec3 lo, hi, center;
    double radius = 1.0;
};

static Bounds computeBounds(const Mesh& m) {
    Bounds b;
    if (m.pos.empty()) return b;
    b.lo = b.hi = m.pos[0];
    for (const Vec3& p : m.pos) {
        b.lo.x = std::min(b.lo.x, p.x); b.hi.x = std::max(b.hi.x, p.x);
        b.lo.y = std::min(b.lo.y, p.y); b.hi.y = std::max(b.hi.y, p.y);
        b.lo.z = std::min(b.lo.z, p.z); b.hi.z = std::max(b.hi.z, p.z);
    }
    b.center = (b.lo + b.hi) * 0.5;
    b.radius = 0.5 * length(b.hi - b.lo);
    if (b.radius < 1.0) b.radius = 1.0;
    return b;
}

static ModelType parseModel(const std::string& s) {
    if (s == "lambert") return MODEL_LAMBERT;
    if (s == "phong") return MODEL_PHONG;
    if (s == "torrance-sparrow" || s == "torrance" ||
        s == "cook-torrance") return MODEL_TORRANCE;
    throw std::runtime_error("Неизвестная модель отражения: " + s);
}

static std::string readFile(const std::string& path) {
    std::ifstream in(path);
    if (!in) throw std::runtime_error("Не удалось открыть JSON: " + path);
    std::ostringstream ss; ss << in.rdbuf();
    return ss.str();
}

int main(int argc, char** argv) {
    try {
        const std::string configPath = argc > 1 ? argv[1] : "config/lambert.json";
        Json cfg = JsonParser(readFile(configPath)).parse();

        // ---- входная карта глубины ----
        const Json& in = cfg["input"];
        std::string inFile = in["file_name"].asStr("DepthMap_Test.dat");
        bool invert = in["invert_depth"].asBool(true);
        double zScale = in["z_scale"].asNum(1.0);

        DepthMap map;
        if (!loadDepthMap(inFile, map)) return 1;
        double dMin, dMax; size_t valid;
        depthRange(map, dMin, dMax, valid);
        std::cout << "Точек объекта: " << valid << ", глубина от " << dMin
                  << " до " << dMax << "\n";

        Mesh mesh = buildMesh(map, zScale, invert);
        std::cout << "Оболочка: " << mesh.pos.size() << " вершин, "
                  << mesh.triangles() << " треугольников\n";

        // ---- материал и модель отражения ----
        const Json& rm = cfg["reflection_model"];
        ModelType model = parseModel(rm["type"].asStr("lambert"));
        Material mat;
        mat.albedo = jsonVec(rm["albedo"], mat.albedo);
        mat.ambient = rm["ambient"].asNum(mat.ambient);
        mat.diffuse = rm["diffuse"].asNum(mat.diffuse);
        mat.specular = rm["specular"].asNum(mat.specular);
        mat.shininess = rm["shininess"].asNum(mat.shininess);
        mat.f0 = rm["f0"].asNum(mat.f0);
        mat.roughness = rm["roughness"].asNum(mat.roughness);

        // ---- источник света ----
        const Json& lt = cfg["light"];
        Light light;
        light.direction = normalize(jsonVec(lt["direction"], light.direction));
        light.color = jsonVec(lt["color"], light.color);
        light.intensity = lt["intensity"].asNum(light.intensity);

        // ---- камера ----
        const Json& cm = cfg["camera"];
        Bounds bnd = computeBounds(mesh);
        Camera cam;
        cam.up = jsonVec(cm["up"], Vec3(0, 1, 0));
        cam.fovY = cm["fov_y"].asNum(38.0);
        Vec3 dir = normalize(jsonVec(cm["direction"], Vec3(0.45, 0.55, 1.0)));
        double margin = cm["margin"].asNum(1.20);
        double dist = bnd.radius / std::sin(cam.fovY * 0.5 * PI / 180.0) * margin;
        cam.target = bnd.center;
        cam.pos = bnd.center + dir * dist;
        if (cm.has("position")) cam.pos = jsonVec(cm["position"], cam.pos);
        if (cm.has("target")) cam.target = jsonVec(cm["target"], cam.target);

        // ---- экспорт оболочки ----
        const Json& out = cfg["output"];
        std::string meshFile = out["file_name"].asStr("mesh.obj");
        std::string format = out["format"].asStr("obj");
        if (format == "stl") exportSTL(meshFile, mesh, "depthmap");
        else if (format == "obj") exportOBJ(meshFile, mesh, "depthmap");
        else if (format == "ply") exportPLY(meshFile, mesh, "depthmap");
        else std::cerr << "Неизвестный формат оболочки: "
                       << format << "\n";

        // ---- изображение ----
        if (out.has("image_file")) {
            int W = (int)out["image_width"].asNum(1000);
            int H = (int)out["image_height"].asNum(750);
            std::string mode = out["image_mode"].asStr("shaded");
            Vec3 bg = jsonVec(cfg["background"], Vec3(0.93, 0.94, 0.96));
            Image img(W, H, bg);
            if (mode == "wireframe") renderWireframe(mesh, cam, bg, img);
            else if (mode == "normals") renderWithNormals(mesh, cam, light, mat, model, img);
            else renderShaded(mesh, cam, light, mat, model, img);
            saveBMP(out["image_file"].asStr("render.bmp"), img);
            std::cout << "Режим изображения: " << mode << "\n";
        }
        std::cout << "Готово.\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "Ошибка: " << e.what() << "\n";
        return 1;
    }
}
