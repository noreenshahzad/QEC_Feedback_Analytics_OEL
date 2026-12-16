// serial.cpp: Project 3, QEC Feedback Analytics (serial baseline)
// Build: g++ -O2 serial.cpp -o serial
// Run:   ./serial corpus > serial_output.txt   (time goes to stderr)
#include <bits/stdc++.h>
#include <dirent.h>
using namespace std;

static vector<string> list_files(const string& dir) {
    vector<string> v;
    DIR* d = opendir(dir.c_str());
    if (!d) { fprintf(stderr, "cannot open %s\n", dir.c_str()); exit(1); }
    while (dirent* e = readdir(d)) {
        string n = e->d_name;
        if (n.size() > 4 && n.substr(n.size() - 4) == ".txt") v.push_back(dir + "/" + n);
    }
    closedir(d);
    sort(v.begin(), v.end());       // same order in every version
    return v;
}

static string read_file(const string& p) {
    ifstream f(p, ios::binary);
    stringstream ss; ss << f.rdbuf();
    return ss.str();
}

// A word = run of a-z (lower-cased). Everything else is a separator.
static void count_buffer(const string& buf, unordered_map<string, long>& m, long& total) {
    string w;
    for (char ch : buf) {
        if (ch >= 'A' && ch <= 'Z') ch += 32;
        if (ch >= 'a' && ch <= 'z') w.push_back(ch);
        else if (!w.empty()) { m[w]++; total++; w.clear(); }
    }
    if (!w.empty()) { m[w]++; total++; }
}

static void report(const unordered_map<string, long>& m, long total) {
    static const set<string> stop = {"the","a","an","and","is","was","were","are","to","of",
        "in","on","for","with","it","this","that","very","not","but","be","has","have","had",
        "i","we","our","my"};
    vector<pair<string, long>> v;
    for (auto& kv : m) if (!stop.count(kv.first)) v.push_back(kv);
    sort(v.begin(), v.end(), [](const auto& a, const auto& b) {
        return a.second != b.second ? a.second > b.second : a.first < b.first; });
    printf("TOTAL=%ld DISTINCT=%zu\n", total, m.size());
    for (int i = 0; i < 20 && i < (int)v.size(); i++)
        printf("%s %ld\n", v[i].first.c_str(), v[i].second);
}

int main(int argc, char** argv) {
    string dir = argc > 1 ? argv[1] : "corpus";
    vector<string> files = list_files(dir);
    vector<string> data;
    for (auto& f : files) data.push_back(read_file(f));   // I/O outside timing

    auto t0 = chrono::steady_clock::now();
    unordered_map<string, long> m; long total = 0;
    for (auto& d : data) count_buffer(d, m, total);
    auto t1 = chrono::steady_clock::now();

    report(m, total);
    fprintf(stderr, "%.6f\n", chrono::duration<double>(t1 - t0).count());
    return 0;
}