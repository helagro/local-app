#include "note_sync.hpp"

#include "api/python_server/python_server.hpp"
#include "utils/log.hpp"
#include "vault/vault.hpp"
#include <algorithm>
#include <filesystem>
#include <nlohmann/json.hpp>
#include <string>
#include <vector>

using json = nlohmann::json;

namespace {
struct NoteSyncChange {
  std::string id;
  std::string content;
  std::string pFormatContent;
  std::string due_date;
  std::vector<std::string> labels;
  std::vector<std::string> destinations;
};

void from_json(const json &j, NoteSyncChange &syncItem) {
  j.at("id").get_to(syncItem.id);
  j.at("content").get_to(syncItem.content);
  j.at("pFormatContent").get_to(syncItem.pFormatContent);
  j.at("dueDate").get_to(syncItem.due_date);
  syncItem.labels = j.value("labels", std::vector<std::string>{});
  j.at("destinations").get_to(syncItem.destinations);
}

bool valid_destination(const std::filesystem::path &path) {
  const auto normalized = path.lexically_normal();
  return !path.is_absolute() && !normalized.empty() && *normalized.begin() == "p" &&
         std::none_of(normalized.begin(), normalized.end(), [](const auto &part) { return part == ".."; });
}
} // namespace

void sync_note_changes() {
  std::string changes_str;
  if (!python_server_get("/note-sync/changes", &changes_str)) {
    app_log("Failed to fetch note sync changes");
    return;
  }

  if (!is_socket_working()) {
    app_log("Socket is not working. Cannot sync note changes.");
    return;
  }

  try {
    const json changes = json::parse(changes_str);
    for (const auto &entry : changes) {
      try {
        const NoteSyncChange syncItem = entry.get<NoteSyncChange>();
        bool synced = false;
        for (const auto &destination : syncItem.destinations) {
          const auto relative_path = find_note_path("p", destination);
          if (!relative_path) {
            app_log("Could not find syncItem sync destination: " + destination);
            continue;
          }

          const File target = get_file(*relative_path);
          if (!target.append(syncItem.pFormatContent)) {
            app_log("Failed to append note sync change to: " + target.get_path());
            continue;
          }
          app_log("Synced \"" + syncItem.pFormatContent + "\" to \"" + target.get_path() + "\"");
          synced = true;
        }
        if (synced) python_server_socket("COMPLETE " + syncItem.id);
      } catch (const json::exception &e) {
        app_log(std::string("Invalid note sync change: ") + e.what() + ": " + entry.dump());
      }
    }
  } catch (const json::exception &e) {
    app_log(std::string("Failed to parse note sync changes: ") + e.what());
  }
}
