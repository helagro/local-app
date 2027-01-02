#pragma once

#include "classes/File.hpp"
#include "constants.hpp"
#include <filesystem>
#include <list>
#include <optional>

File get_file(STANDARD_FILES std_file);
File get_file(std::string relative_path);
std::list<File> get_files(std::string relative_folder_path, bool recursive = false);
std::optional<std::string> find_note_path(std::string root_relative_path, std::string note_name);
void sync_vault();
