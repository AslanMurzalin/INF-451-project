import request from './api';

export const enrollmentsService = {
  async getCourseStudents(courseId) {
    return await request(`/enrollments/course/${courseId}`);
  },

  async searchStudentsForCourse(courseId, query = '', departmentId = null, limit = 50) {
    const params = new URLSearchParams({
      course_id: String(courseId),
      limit: String(limit),
    });
    if (query && query.trim()) {
      params.set('q', query.trim());
    }
    if (departmentId) {
      params.set('department_id', String(departmentId));
    }
    return await request(`/enrollments/students/search?${params.toString()}`);
  },

  async bulkEnroll(courseId, studentIds, source = 'manual') {
    return await request(`/enrollments/course/${courseId}/bulk`, {
      method: 'POST',
      body: {
        student_ids: studentIds.map(Number),
        source,
      },
    });
  },

  async removeStudent(courseId, studentId) {
    return await request(`/enrollments/course/${courseId}/student/${studentId}`, {
      method: 'DELETE',
    });
  },

  async getMyCourses() {
    return await request('/enrollments/my-courses');
  },
};

export default enrollmentsService;
