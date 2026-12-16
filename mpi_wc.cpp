
#include <bits/stdc++.h>
#include <dirent.h>
#include <mpi.h>
using namespace std;

static vector<string> list_files(const string& dir) {
    vector<string> v;
    DIR* d = opendir(dir.c_str());

    if (!d) {
        fprintf(stderr, "Cannot open %s\n", dir.c_str());
        MPI_Abort(MPI_COMM_WORLD, 1);
    }

    while (dirent* e = readdir(d)) {
        string n = e->d_name;
        if (n.size() > 4 &&
            n.substr(n.size() - 4) == ".txt")
            v.push_back(dir + "/" + n);
    }

    closedir(d);
    sort(v.begin(), v.end());
    return v;
}

static string read_file(const string& p) {
    ifstream f(p, ios::binary);
    stringstream ss;
    ss << f.rdbuf();
    return ss.str();
}

static void count_buffer(
    const string& buf,
    unordered_map<string, long long>& m,
    long long& total
) {
    string w;

    for (char ch : buf) {
        if (ch >= 'A' && ch <= 'Z')
            ch += 32;

        if (ch >= 'a' && ch <= 'z')
            w.push_back(ch);
        else if (!w.empty()) {
            m[w]++;
            total++;
            w.clear();
        }
    }

    if (!w.empty()) {
        m[w]++;
        total++;
    }
}

static void report(
    const unordered_map<string, long long>& m,
    long long total
) {
    static const set<string> stop = {
        "the","a","an","and","is","was","were","are","to","of",
        "in","on","for","with","it","this","that","very","not",
        "but","be","has","have","had","i","we","our","my"
    };

    vector<pair<string, long long>> v;

    for (auto& kv : m)
        if (!stop.count(kv.first))
            v.push_back(kv);

    sort(v.begin(), v.end(),
        [](const auto& a, const auto& b) {
            return a.second != b.second
                ? a.second > b.second
                : a.first < b.first;
        });

    printf("TOTAL=%lld DISTINCT=%zu\n", total, m.size());

    for (int i = 0; i < 20 && i < (int)v.size(); i++)
        printf("%s %lld\n",
            v[i].first.c_str(), v[i].second);
}

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);

    int rank, size;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    string dir = argc > 1 ? argv[1] : "corpus";

    vector<string> files = list_files(dir);
    int n = files.size();

    // Each process reads its assigned files before timing.
    vector<string> data;

    for (int i = rank; i < n; i += size)
        data.push_back(read_file(files[i]));

    unordered_map<string, long long> local;
    long long local_total = 0;

    MPI_Barrier(MPI_COMM_WORLD);
    double t0 = MPI_Wtime();

    // Each process counts its own assigned files.
    for (const string& buf : data)
        count_buffer(buf, local, local_total);

    // Serialize local word counts.
    string serialized;

    for (auto& kv : local)
        serialized += kv.first + " " +
                      to_string(kv.second) + "\n";

    int local_size = serialized.size();

    vector<int> sizes;
    if (rank == 0)
        sizes.resize(size);

    MPI_Gather(
        &local_size, 1, MPI_INT,
        rank == 0 ? sizes.data() : nullptr,
        1, MPI_INT, 0, MPI_COMM_WORLD
    );

    vector<int> displs;
    vector<char> gathered;
    int total_size = 0;

    if (rank == 0) {
        displs.resize(size);

        for (int i = 0; i < size; i++) {
            displs[i] = total_size;
            total_size += sizes[i];
        }

        gathered.resize(total_size);
    }

    MPI_Gatherv(
        serialized.data(), local_size, MPI_CHAR,
        rank == 0 ? gathered.data() : nullptr,
        rank == 0 ? sizes.data() : nullptr,
        rank == 0 ? displs.data() : nullptr,
        MPI_CHAR, 0, MPI_COMM_WORLD
    );

    long long global_total = 0;

    MPI_Reduce(
        &local_total, &global_total,
        1, MPI_LONG_LONG_INT,
        MPI_SUM, 0, MPI_COMM_WORLD
    );

    unordered_map<string, long long> global;

    if (rank == 0) {
        string all(gathered.begin(), gathered.end());
        stringstream ss(all);

        string word;
        long long count;

        while (ss >> word >> count)
            global[word] += count;
    }

    double elapsed = MPI_Wtime() - t0;
    double max_elapsed = 0;

    MPI_Reduce(
        &elapsed, &max_elapsed,
        1, MPI_DOUBLE, MPI_MAX,
        0, MPI_COMM_WORLD
    );

    if (rank == 0) {
        report(global, global_total);
        fprintf(stderr, "%.6f\n", max_elapsed);
    }

    MPI_Finalize();
    return 0;
}
