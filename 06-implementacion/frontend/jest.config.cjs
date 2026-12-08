module.exports = {
  testEnvironment: 'jsdom',
  extensionsToTreatAsEsm: ['.jsx'],
  transform: { '^.+\\.[jt]sx?$': 'babel-jest' },
  moduleNameMapper: {
    '^maplibre-gl$': '<rootDir>/test/maplibreMock.js',
    '^maplibre-gl/dist/maplibre-gl-worker\\.mjs\\?worker&url$': '<rootDir>/test/styleMock.cjs',
    '\\.geojson(?:\\?url)?$': '<rootDir>/test/styleMock.cjs',
    '\\.(css|webp)$': '<rootDir>/test/styleMock.cjs'
  },
  setupFilesAfterEnv: ['<rootDir>/test/jest.setup.js'],
  testMatch: ['<rootDir>/src/**/*.test.[jt]s?(x)'],
  collectCoverageFrom: [
    'src/**/*.{js,jsx}',
    '!src/**/*.test.{js,jsx}',
    '!src/main.jsx'
  ],
  coverageDirectory: '<rootDir>/../../08-pruebas/cobertura/jest',
  coverageReporters: ['text', 'lcov', 'json-summary', 'html'],
  clearMocks: true
};
