import request from './api';

const DEFAULT_SURVEYS = [
  {
    survey_id: 1,
    title: 'Fall 2026 Campus Life & Well-Being Survey',
    description: 'Annual assessment of student life, campus facilities, extracurricular opportunities, and psychological support services.',
    source_type: 'SURVEY',
    start_date: '2026-09-01T00:00:00Z',
    end_date: '2026-12-31T23:59:59Z',
    is_active: true,
    topic: 'Campus Life & Student Well-Being',
    target_audience: 'All Students',
    questions: [
      { id: 'q_campus_sat', type: 'stars', label: 'Overall Campus Atmosphere', required: true },
      { id: 'q_campus_focus', type: 'slidedown', label: 'Top Priority for Improvement', options: ['Study Spaces', 'Cafeteria & Dining', 'Wi-Fi & IT', 'Sports & Clubs'], required: true }
    ]
  },
  {
    survey_id: 2,
    title: 'INF451 Midterm Course & Lab Pace Check',
    description: 'Mid-semester check on lecture clarity, lab workload, and grading turnaround.',
    source_type: 'COURSE_EVALUATION',
    course_id: 1,
    start_date: '2026-09-15T00:00:00Z',
    end_date: '2026-12-30T23:59:59Z',
    is_active: true,
    topic: 'Course Evaluation',
    target_audience: 'Course Students',
    questions: [
      { id: 'q_clarity', type: 'stars', label: 'Lecture Clarity & Examples', required: true },
      { id: 'q_pace', type: 'slidedown', label: 'Course Pacing', options: ['Too Slow', 'Optimal', 'Too Fast'], required: true }
    ]
  },
  {
    survey_id: 3,
    title: 'Campus Dining Services & Nutrition Initiative',
    description: 'Gathering student preferences for cafeteria operating hours, healthy meal alternatives, and pricing.',
    source_type: 'SERVICE_REVIEW',
    service_id: 1,
    start_date: '2026-10-01T00:00:00Z',
    end_date: '2026-12-15T23:59:59Z',
    is_active: true,
    topic: 'Campus Dining & Nutrition',
    target_audience: 'On-Campus Students',
    questions: [
      { id: 'q_food', type: 'stars', label: 'Food Quality & Hygiene', required: true },
      { id: 'q_hours', type: 'slidedown', label: 'Preferred Extended Hours', options: ['Until 20:00', 'Until 22:00', '24/7 Vending'], required: true }
    ]
  }
];

export const surveysService = {
  async getSurveys(page = 1, pageSize = 50, status = null, sourceType = null) {
    try {
      let url = `/surveys?page=${page}&page_size=${pageSize}`;
      if (status) {
        url += `&status=${status}`;
      }
      if (sourceType) {
        url += `&source_type=${encodeURIComponent(sourceType)}`;
      }
      const data = await request(url);
      return data;
    } catch (err) {
      console.warn('Fallback to local surveys catalog:', err);
      let custom = [];
      try {
        custom = JSON.parse(localStorage.getItem('custom_surveys') || '[]');
      } catch {
        custom = [];
      }
      let list = [...custom, ...DEFAULT_SURVEYS];
      if (status === 'active') {
        list = list.filter(s => s.is_active);
      }
      if (sourceType) {
        list = list.filter(s => (s.source_type || 'SURVEY') === sourceType);
      }
      return {
        items: list,
        total: list.length,
        page,
        page_size: pageSize,
        total_pages: 1
      };
    }
  },

  async createSurvey({ title, description, source_type, course_id, service_id, questions, start_date, end_date }) {
    const payload = {
      title,
      description: description || null,
      source_type: source_type || 'SURVEY',
      course_id: course_id ? Number(course_id) : null,
      service_id: service_id ? Number(service_id) : null,
      questions: questions || [],
      start_date,
      end_date,
    };
    try {
      return await request('/surveys', {
        method: 'POST',
        body: payload,
      });
    } catch (err) {
      if (err?.status && err.status < 500) {
        throw err;
      }
      console.warn('Backend unavailable, saving custom survey locally:', err);
      const custom = JSON.parse(localStorage.getItem('custom_surveys') || '[]');
      const newSurvey = {
        survey_id: Date.now(),
        ...payload,
        is_active: true,
        topic: source_type || 'Custom Survey',
        target_audience: 'Students',
      };
      localStorage.setItem('custom_surveys', JSON.stringify([newSurvey, ...custom]));
      return newSurvey;
    }
  },

  async deleteSurvey(surveyId) {
    try {
      return await request(`/surveys/${surveyId}`, { method: 'DELETE' });
    } catch (err) {
      if (err?.status && err.status < 500) {
        throw err;
      }
      const custom = JSON.parse(localStorage.getItem('custom_surveys') || '[]');
      localStorage.setItem(
        'custom_surveys',
        JSON.stringify(custom.filter(s => s.survey_id !== Number(surveyId)))
      );
      return { message: 'Survey deleted locally.' };
    }
  },

  async getActiveSurveys() {
    return this.getSurveys(1, 50, 'active');
  },

  async getSurveyById(surveyId) {
    try {
      return await request(`/surveys/${surveyId}`);
    } catch (err) {
      console.warn('Fallback to local survey item:', err);
      return DEFAULT_SURVEYS.find(s => s.survey_id === Number(surveyId)) || DEFAULT_SURVEYS[0];
    }
  }
};

export default surveysService;
