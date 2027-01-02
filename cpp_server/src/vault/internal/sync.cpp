#include "../vault.hpp"
#include <array>
#include <cstdio>
#include <memory>
#include <string>
#include "utils/log.hpp"

void sync_vault() {
  std::unique_ptr<FILE, decltype(&pclose)> pipe(popen("./scripts/sync.sh 2>&1", "r"), pclose);
  if (!pipe) {
    app_log("Failed to start vault sync script.");
    return;
  }

  std::string output;
  std::array<char, 256> buffer{};
  while (fgets(buffer.data(), static_cast<int>(buffer.size()), pipe.get()) != nullptr) {
    output += buffer.data();
  }

  const int status = pclose(pipe.release());
  if (!output.empty()) {
    for (char &ch : output) {
      if (ch == '\n' || ch == '\r') {
        ch = ' ';
      }
    }
    app_log("Vault sync output: " + output);
  }
  if (status != 0) {
    app_log("Vault sync script exited with status " + std::to_string(status) + ".");
  }
}
