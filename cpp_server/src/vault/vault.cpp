#include "classes/File.hpp"
#include "constants.hpp"
#include "config/env_variables.hpp"
#include "internal/path.hpp"
#include <algorithm>
#include <filesystem>
#include <list>

/* =============================== NAMESPACES =============================== */

using namespace std::filesystem;

namespace {
File get_file(path file_path) { return File(file_path); }
} // namespace

/* ================================ FUNCTIONS =============================== */

File get_file(STANDARD_FILES std_file) {
  const path file_path = get_standard_file(std_file);

  return get_file(file_path);
}

File get_file(std::string relative_path) {
  const path file_path = get_vault_file(relative_path);

  return get_file(file_path);
}

std::list<File> get_files(std::string relative_folder_path, bool recursive) {
  const path file_path = get_vault_file(relative_folder_path);

  std::filesystem::directory_iterator iterator(file_path);
  std::list<File> files;

  for (const auto &entry : iterator) {
    if (entry.is_directory() && recursive) {
      const std::string sub_folder_path = entry.path().string();
      const std::list<File> sub_folder_files = get_files(sub_folder_path, recursive);
      files.insert(files.end(), sub_folder_files.begin(), sub_folder_files.end());
    }

    if (!entry.is_regular_file()) {
      continue;
    }

    const path file_path = entry.path();
    files.push_back(File(file_path));
  }

  return files;
}

std::optional<std::string> find_note_path(std::string root_relative_path, std::string note_name) {
  if (note_name.empty() || path(note_name).has_parent_path() || path(note_name).has_extension()) {
    return std::nullopt;
  }

  const path vault_root = path(get_env_variables()->vault);
  const path root_relative(root_relative_path);
  if (root_relative.is_absolute() || std::any_of(root_relative.begin(), root_relative.end(), [](const auto &part) { return part == ".."; })) {
    return std::nullopt;
  }

  const path search_root = vault_root / root_relative;
  std::error_code error;
  if (!is_directory(search_root, error) || error) return std::nullopt;

  for (recursive_directory_iterator it(search_root, error), end; it != end && !error; it.increment(error)) {
    if (!it->is_regular_file(error) || error || it->path().extension() != ".md" || it->path().stem() != note_name) continue;
    return relative(it->path(), vault_root).generic_string();
  }
  return std::nullopt;
}
