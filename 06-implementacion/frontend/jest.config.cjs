module.exports = {
  testEnvironment: 'jsdom',
  extensionsToTreatAsEsm: ['.jsx'],
  transform: { '^.+\\.[jt]sx?$': 'babel-jest' },
  moduleNameMapper: { '\\.css$': '<rootDir>/test/styleMock.cjs' },
  setupFilesAfterEnv: ['<rootDir>/test/jest.setup.js'],
  testMatch: ['<rootDir>/src/**/*.test.[jt]s?(x)'],
  collectCoverageFrom: [
    'src/api.js',
    'src/map-data.js',
    'src/App.jsx',
    '!src/main.jsx'
  ],
  coverageDirectory: '<rootDir>/../../08-pruebas/cobertura/jest',
  coverageReporters: ['text', 'lcov', 'json-summary', 'html'],
  clearMocks: true
};
