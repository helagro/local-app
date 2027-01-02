#include "File.hpp"
#include <fstream>
#include <sstream>
#include <string>

File::File(const path file_path) : file_path(file_path) {}

std::string File::get_path() const { return file_path.string(); }

std::optional<std::string> File::read() {
  std::ifstream file(file_path);
  if (!file) {
    return std::nullopt;
  }

  std::stringstream buffer;
  buffer << file.rdbuf();

  if (file.bad()) {
    return std::nullopt;
  }

  return buffer.str();
}

const bool File::write(std::string content) const {
  std::ofstream file(file_path);
  if (!file) {
    return false;
  }
  file << content;
  return true;
}

const bool File::append(std::string content) const {
  std::ofstream file(file_path, std::ios::app);
  if (!file) {
    return false;
  }

  file << content;
  return static_cast<bool>(file);
}
