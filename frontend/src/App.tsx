import { Routes, Route } from "react-router-dom";
import AppLayout from "./layouts/AppLayout";
import Dashboard from "./pages/Dashboard";
import SurveyList from "./pages/surveys/SurveyList";
import SurveyCreate from "./pages/surveys/SurveyCreate";
import SurveyEdit from "./pages/surveys/SurveyEdit";
import SurveyDetail from "./pages/surveys/SurveyDetail";
import QuestionnairePreview from "./pages/surveys/QuestionnairePreview";
import Calls from "./pages/Calls";
import VoiceTest from "./pages/VoiceTest";
import RespondentSession from "./pages/RespondentSession";
import ReviewDashboard from "./pages/ReviewDashboard";
import ReviewSurvey from "./pages/ReviewSurvey";
import RespondentDirectory from "./pages/RespondentDirectory";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<Dashboard />} />

        {/* Survey routes */}
        <Route path="/surveys" element={<SurveyList />} />
        <Route path="/surveys/new" element={<SurveyCreate />} />
        <Route path="/surveys/:id" element={<SurveyDetail />} />
        <Route path="/surveys/:id/questionnaire" element={<QuestionnairePreview />} />
        <Route path="/surveys/:id/edit" element={<SurveyEdit />} />

        {/* Future stages */}
        <Route path="/respondents" element={<RespondentDirectory />} />
        <Route path="/calls" element={<Calls />} />
        {import.meta.env.DEV && <Route path="/voice" element={<VoiceTest />} />}
        <Route path="/review" element={<ReviewDashboard />} />
        <Route path="/review/:surveyId" element={<ReviewSurvey />} />
      </Route>
      <Route path="/respond/:token" element={<RespondentSession />} />
    </Routes>
  );
}
