// omp_wc.cpp: Project 3, OpenMP version
// Build: g++ -O2 -fopenmp omp_wc.cpp -o omp_wc
// Run:   OMP_NUM_THREADS=4 ./omp_wc corpus local > omp_out.txt   (time on stderr)
//        mode = critical | local ; schedule via OMP_SCHEDULE="static" or "dynamic,1"
#include <bits/stdc++.h>
#include <dirent.h>
#include <omp.h>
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
    sort(v.begin(), v.end());
    return v;
}
static string read_file(const string& p) {
    ifstream f(p, ios::binary); stringstream ss; ss << f.rdbuf(); return ss.str();
}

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
    string dir  = argc > 1 ? argv[1] : "corpus";
    string mode = argc > 2 ? argv[2] : "local";
    vector<string> files = list_files(dir);
    int n = files.size();
    vector<string> data(n);
    for (int i = 0; i < n; i++) data[i] = read_file(files[i]);   // I/O outside timing

    unordered_map<string, long> global; long total = 0;
    double t0 = omp_get_wtime();

    if (mode == "critical") {
        // Strategy A: one shared map, lock on EVERY word (correct but slow)
        #pragma omp parallel for schedule(runtime)
        for (int i = 0; i < n; i++) {
            string w; const string& buf = data[i];
            long lt = 0;
            auto add = [&]() {
                #pragma omp critical(map_update)
                { global[w]++; }
                lt++; w.clear();
            };
            for (char ch : buf) {
                if (ch >= 'A' && ch <= 'Z') ch += 32;
                if (ch >= 'a' && ch <= 'z') w.push_back(ch);
                else if (!w.empty()) add();
            }
            if (!w.empty()) add();
            #pragma omp atomic
            total += lt;
        }
    } else {
        // Strategy B: private map per thread, merged once at the end
        #pragma omp parallel
        {
            unordered_map<string, long> local; long lt = 0;
            #pragma omp for schedule(runtime)
            for (int i = 0; i < n; i++) count_buffer(data[i], local, lt);
            #pragma omp critical(merge)
            {
                for (auto& kv : local) global[kv.first] += kv.second;
                total += lt;
            }
        }
    }
    double t1 = omp_get_wtime();

    report(global, total);
    fprintf(stderr, "%.6f\n", t1 - t0);
    return 0;
}