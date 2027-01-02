
#include "api/python_server/python_server.hpp"
#include "config/env_variables.hpp"
#include "config/json_config_handler.hpp"
#include "features/content_filter/content_filter.hpp"
#include "features/content_sorter/content_sorter.hpp"
#include "features/file_shell/file_shell.hpp"
#include "features/log_trimmer/log_trimmer.hpp"
#include "features/note_sync/note_sync.hpp"
#include "features/scheduled/scheduled.hpp"
#include "features/status/status.hpp"
#include "server/server.h"
#include "utils/log.hpp"
#include "vault/classes/File.hpp"
#include "vault/constants.hpp"
#include "vault/vault.hpp"
#include <iostream>
#include <thread>

namespace {
void write_logs() {
  const JsonConfig config = get_config();
  if (!config.feature_toggle.sync_logs) {
    app_log("Syncing logs is disabled");
    return;
  }

  const File logs_file(get_file(LOG_FILE));

  const std::string logs_string = "```c\n" + get_logs_string() + "```\n";
  const bool write_success = logs_file.write(logs_string);

  if (!write_success) {
    app_log("Failed to write logs to file.");
  }
}

std::chrono::minutes get_sync_rate(JsonConfig &config) {
  const unsigned int sync_rate_mins = config.sync_rate_mins > 0 ? config.sync_rate_mins : 1;

  const std::time_t t = std::time(nullptr);
  const std::tm *tm_ptr = std::localtime(&t);
  const u_short current_hour = tm_ptr->tm_hour;
  const bool is_night = current_hour > 22 || current_hour < 7;

  return std::chrono::minutes(is_night ? sync_rate_mins * 3 : sync_rate_mins);
}
} // namespace

/* ================================== MAIN ================================== */

int main() {
  app_log("Application started.");

  const bool env_load_success = load_env_variables();
  if (!env_load_success) {
    return 1;
  }

  const EnvVariables *env = get_env_variables();

  app_log("Environment variable \"VAULT\":", ' ');
  app_log(env->vault, '\n', false);

  load_config(true);

  std::thread server_thread(run_server);

  /* main loop ---------------------------------------------------------------- */

  JsonConfig config = get_config();
  unsigned long loop_count = 0;

  while (config.feature_toggle.master_switch) {
    sync_vault();

    if (config.feature_toggle.scheduled_sync) {

      if (config.feature_toggle.file_shell) {
        run_file_shell();
      }

      if (config.feature_toggle.note_sync) {
        sync_note_changes();
      }

      if (config.feature_toggle.log_trimmer) {
        const unsigned int trim_frequency = config.trim_option.trim_frequency;
        if (trim_frequency > 0 && loop_count % trim_frequency == 0) {
          trim_logs();
        }
      }

      if (config.feature_toggle.content_sorter) {
        sort_content();
      }

      if (config.feature_toggle.scheduled_commands) {
        run_scheduled();
      }

      if (config.feature_toggle.content_filter) {
        filter_content();
      }

      write_status();
    } else {
      app_log("Scheduled sync is disabled");
    }

    write_logs();
    sync_vault();

    std::this_thread::sleep_for(get_sync_rate(config));

    if (config.feature_toggle.scheduled_sync) {
      app_log("", '\n', false);
    }

    try {
      load_config();
    } catch (const std::exception &e) {
      app_log("Failed to reload config file.");
      app_log(e.what());
    }

    config = get_config();
    loop_count++;
  }

  /* exiting ------------------------------------------------------------------ */

  const std::string master_switch_status = config.feature_toggle.master_switch ? "ON" : "OFF";
  app_log("Master switch is: " + master_switch_status);
  app_log("Exiting application");

  write_logs();
  server_thread.join();

  return 0;
}
