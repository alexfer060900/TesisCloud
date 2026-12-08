# Security and Privacy Documentation - Plataforma Judicial

## Data Protection (LOPDP Compliance)

This platform handles sensitive judicial data and must comply with Spanish data protection regulations (LOPDGDD / GDPR).

### Data Categories

1. **Personal Data**: Names, IDs, email addresses, roles of users (judges, secretaries, administrators)
2. **Case Data**: Case numbers, titles, descriptions, plaintiff/defendant information
3. **Audio Content**: Recorded judicial meetings, transcriptions, and generated acts
4. **Authentication Data**: JWT tokens, password hashes (bcrypted)

### Security Measures

#### Authentication & Authorization
- JWT-based authentication with HS256 algorithm
- Passwords hashed using bcrypt (no plaintext storage)
- Role-based access control (ADMIN, JUDGE, SECRETARY, VIEWER)
- Token expiration: 480 minutes (8 hours)
- Password requirement: minimum complexity not enforced currently (consider adding)

#### Data Encryption
- **At rest**: PostgreSQL database encryption recommended (pg_tde or disk encryption)
- **In transit**: HTTPS via Caddy reverse proxy (TLS 1.3)
- **Sensitive fields**: Consider encrypting judge_name, plaintiff, defendant at application level if highly sensitive

#### Retention Policy
- Audio files retained until associated transcriptions and acts are generated
- Transcriptions retained for the duration of the associated case
- Audit logs retained minimum 1 year for compliance
- Old audio files and transcriptions should be purged periodically

### Privacy Protections

#### User Consent
- Users must consent to audio recording and processing
- Transcription storage implies consent from all parties involved

#### Data Minimization
- Only collect necessary fields for each entity
- Avoid storing unnecessary personal data
- IP addresses recorded in audit logs for security monitoring

#### Rights Management
- **Access**: Users can view their own data
- **Rectification**: Users can update their profile information
- **Deletion**: Associated data (audio, transcriptions, acts) deleted when expediente is deleted
- **Portability**: Data export functionality can be implemented

### Security Recommendations

1. **Environment Variables**: Never commit real `.env` files (already covered by .gitignore)
2. **Secret Rotation**: Rotate SECRET_KEY and HUGGINGFACE_TOKEN regularly
3. **HTTPS Everywhere**: Ensure all traffic uses TLS
4. **Rate Limiting**: Implement API rate limiting to prevent abuse
5. **Input Validation**: Validate all user inputs to prevent injection attacks
6. **Dependency Updates**: Regularly update dependencies (pyannote, speechbrain, etc.)
7. **CORS Configuration**: Restrict origins in production (currently allows localhost:3000)

### LOPDGDD Specific Considerations

- Designate a Data Protection Officer (DPO) if processing special categories of data
- Conduct Data Protection Impact Assessment (DPIA) given the judicial nature of the data
- Implement breach notification procedures (within 72 hours of discovery)
- Maintain records of processing activities
- Ensure data subject rights mechanisms are in place

### Audit Logging

The platform logs the following actions:
- User logins and logouts
- Create, read, update, delete operations
- Transcription generation
- Act generation
- File exports

Audit logs include: user ID, action type, resource type, resource ID, IP address, user agent, and timestamp.