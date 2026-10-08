from setuptools import find_packages, setup

package_name = 'meshmerize_core'

setup(
    name=package_name,
    version='0.1.0',
    # Automatically discover Python packages under src/meshmerize_core
    packages=find_packages(exclude=['test']),
    data_files=[
        # Register package with the ament resource index
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        # Install package.xml into share directory
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Nikhil',
    maintainer_email='nikhil@localhost.localdomain',
    description='Meshmerize mission node and control helpers.',
    license='Proprietary',
    # Console executable entry points exposed as ros2 run meshmerize_core <entry_point>
    entry_points={
        'console_scripts': [
            # Main autonomous mission runner node executable
            'meshmerize_runner = meshmerize_core.meshmerize_runner:main',
        ],
    },
)
