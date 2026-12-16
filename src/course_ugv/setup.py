from setuptools import setup
from glob import glob
import os

package_name = 'course_ugv'
model_root = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'models')

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
         ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml'),),
        (os.path.join('share', package_name, 'worlds'), glob('worlds/*')),
        (os.path.join('share', package_name, 'rviz'), glob('rviz/*.rviz')),
        (os.path.join('share', package_name, 'maps'), glob('maps/*')),
        *[(os.path.join('share', package_name, 'models', os.path.relpath(d, model_root)), [os.path.relpath(os.path.join(d, f), os.path.dirname(model_root)) for f in files]) for d, _, files in os.walk(model_root) if files],
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Course Staff',
    maintainer_email='course@university.edu',
    description='AI Unmanned Systems Course - UGV lab package',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'semantic_console = course_ugv.semantic_console:main',
            'semantic_navigator = course_ugv.semantic_navigator:main',
            'semantic_detector = course_ugv.semantic_detector:main',
            'semantic_language = course_ugv.semantic_language:main',
            'perception = course_ugv.perception:main',
            'patrol_system = course_ugv.patrol_system:main',
            'bt_patrol = course_ugv.bt_patrol:main',
            # 园区自主巡检完整 demo
            'park_patrol = course_ugv.park_patrol:main',
            'park_patrol_report = course_ugv.report_logger:main',
        ],
    },
)
