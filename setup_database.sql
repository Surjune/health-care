-- Create a table for storing Chest X-ray cases
CREATE TABLE IF NOT EXISTS cases (
    case_id TEXT PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    priority TEXT CHECK (priority IN ('High', 'Medium', 'Routine')),
    confidence_score FLOAT,
    image_quality TEXT CHECK (image_quality IN ('Good', 'Poor')),
    image_url TEXT,
    ai_finding TEXT,
    status TEXT DEFAULT 'Pending' CHECK (status IN ('Pending', 'Reviewed', 'Deferred')),
    radiologist_feedback TEXT
);

-- Create a table for logging radiologist actions
CREATE TABLE IF NOT EXISTS audit_logs (
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id TEXT REFERENCES cases(case_id),
    action TEXT,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Insert dummy data for demonstration (optional, can be done via app)
INSERT INTO cases (case_id, priority, confidence_score, image_quality, image_url, ai_finding, status)
VALUES
('CX-2024-001', 'High', 0.95, 'Good', 'assets/chest_xray_pneumonia.png', 'Potential consolidation in right lower lobe.', 'Pending'),
('CX-2024-002', 'Routine', 0.12, 'Good', 'assets/chest_xray_normal.png', 'No acute cardiopulmonary abnormality.', 'Pending'),
('CX-2024-003', 'Medium', 0.65, 'Good', 'assets/chest_xray_nodule.png', 'Nodule-like opacity in upper left lung.', 'Pending');
