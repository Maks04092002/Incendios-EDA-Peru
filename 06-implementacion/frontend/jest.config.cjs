module.exports = {
  testEnvironment: 'jsdom',
  extensionsToTreatAsEsm: ['.jsx'],
  transform: { '^.+\\.[jt]sx?$': 'babel-jest' },
  moduleNameMapper: {
    '^maplibre-gl$': '<rootDir>/test/maplibreMock.js',
    '^maplibre-gl/dist/maplibre-gl-worker\\.mjs\\?worker&url$': '<rootDir>/test/styleMock.cjs',
    '\\.css$': '<rootDir>/test/styleMock.cjs'
  },
  setupFilesAfterEnv: ['<rootDir>/test/jest.setup.js'],
  testMatch: ['<rootDir>/src/**/*.test.[jt]s?(x)'],
  collectCoverageFrom: [
    'src/api.js',
    'src/map-data.js',
    'src/Mapa.jsx',
    'src/App.jsx',
    '!src/main.jsx'
  ],
  coverageDirectory: '<rootDir>/../../08-pruebas/cobertura/jest',
  coverageReporters: ['text', 'lcov', 'json-summary', 'html'],
  clearMocks: true
};
