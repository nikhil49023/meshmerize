cmake_minimum_required(VERSION 3.8)
project(meshmerize_simulation)

find_package(ament_cmake REQUIRED)
install(DIRECTORY config models worlds DESTINATION share/${PROJECT_NAME})
# Blender helpers are development tools, not ROS nodes.
install(DIRECTORY scripts DESTINATION share/${PROJECT_NAME}
  FILES_MATCHING PATTERN "*.py" PATTERN "__pycache__" EXCLUDE)
install(PROGRAMS scripts/build_arena.py scripts/verify_simulation.py
  DESTINATION lib/${PROJECT_NAME})
install(FILES scripts/asset_paths.py DESTINATION lib/${PROJECT_NAME})

ament_package()
